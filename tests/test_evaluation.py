import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from smart_traffic.agents.actuated import GapOutAgent
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.evaluation.compare import evaluate, pick_median_run, summarize, summary_markdown
from smart_traffic.evaluation.plots import plot_fairness, plot_learning_curves, plot_mean_wait
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.evaluation.seeds import EPISODE_SEED_RANGE, TEST_SEEDS, TRAINING_RUN_SEEDS, VALIDATION_SEEDS
from smart_traffic.simulation.scenarios import Scenario

SHORT = Scenario("short", "Kurz", 60, ((60, (0.2, 0.2, 0.2, 0.2)),))


def row(c, seed, wait, lanes=(1, 2, 3, 4), guard=0, waits=(1, 1, 1, 1), arrivals=(1, 1, 1, 1)):
    return {"controller": c, "scenario": "s", "seed": seed, "mean_wait": wait,
            "lane_max_wait": list(lanes), "guard_interventions": guard,
            "lane_total_wait": list(waits), "lane_arrived": list(arrivals)}


LABELS = {"normal": "Normaler Verkehr", "rushhour_ns": "Rushhour Nord–Süd"}


def hand_made_summary(runs=2):
    def entry(wait, std, longest):
        return {"mean_wait": wait, "mean_wait_std": std, "improvement": 0.0, "improvement_std": 0.0,
                "win_rate": 0.0, "wins": 0, "n_seeds": 50, "max_lane_wait": longest,
                "mean_wait_ns": wait + 1, "mean_wait_ow": wait - 1,
                "max_wait_ns": longest, "max_wait_ow": longest // 2, "guard_interventions": 0.0}
    return {name: {"tagesplan": entry(30.0, 3.0, 80), "bester_plan": entry(25.0, 2.0, 70),
                   "faustregel": entry(22.0, 4.0, 90),
                   **{f"agent_run{i}": entry(20.0 + i, 2.0, 60 + i) for i in range(1, runs + 1)}}
            for name in ("normal", "rushhour_ns")}


class CompareTests(unittest.TestCase):
    def test_summarize_pairs_by_seed(self):
        rows = [row("base", 1, 10), row("base", 2, 20), row("ag", 1, 5, guard=2), row("ag", 2, 25, (9, 0, 0, 0))]
        s = summarize(rows, "base")["s"]
        self.assertAlmostEqual(s["ag"]["improvement"], 0.125)
        self.assertAlmostEqual(s["ag"]["win_rate"], 0.5)
        self.assertEqual(s["ag"]["max_lane_wait"], 9)
        self.assertAlmostEqual(s["ag"]["guard_interventions"], 1.0)
        self.assertEqual((s["ag"]["wins"], s["ag"]["n_seeds"]), (1, 2))
        self.assertEqual((s["base"]["improvement"], s["base"]["win_rate"]), (0.0, 0.0))
        self.assertEqual((s["base"]["wins"], s["base"]["n_seeds"]), (0, 2))

    def test_summarize_reports_each_direction(self):
        # Nord/Süd = lanes 0 and 1, Ost/West = lanes 2 and 3; mean wait per axis = waits / arrivals on that axis
        rows = [row("base", 1, 10, lanes=(87, 40, 23, 5), waits=(300, 100, 80, 20), arrivals=(20, 20, 10, 10)),
                row("base", 2, 12, lanes=(50, 60, 10, 12), waits=(150, 90, 30, 30), arrivals=(10, 20, 5, 5)),
                row("ag", 1, 6, lanes=(22, 10, 68, 30), waits=(120, 80, 50, 40), arrivals=(20, 20, 10, 10)),
                row("ag", 2, 7, lanes=(15, 20, 40, 55), waits=(60, 60, 45, 45), arrivals=(10, 20, 5, 5))]
        s = summarize(rows, "base")["s"]
        self.assertAlmostEqual(s["base"]["mean_wait_ns"], 9.0)  # 400 / 40 = 10 and 240 / 30 = 8
        self.assertAlmostEqual(s["base"]["mean_wait_ow"], 5.5)  # 100 / 20 = 5 and 60 / 10 = 6
        self.assertEqual((s["base"]["max_wait_ns"], s["base"]["max_wait_ow"]), (87, 23))
        self.assertAlmostEqual(s["ag"]["mean_wait_ns"], 4.5)  # 200 / 40 = 5 and 120 / 30 = 4
        self.assertAlmostEqual(s["ag"]["mean_wait_ow"], 6.75)  # 90 / 20 = 4.5 and 90 / 10 = 9
        self.assertEqual((s["ag"]["max_wait_ns"], s["ag"]["max_wait_ow"]), (22, 68))
        self.assertEqual((s["base"]["max_lane_wait"], s["ag"]["max_lane_wait"]), (87, 68))  # kept, max of both

    def test_summarize_axis_without_arrivals_has_zero_mean_wait(self):
        rows = [row("base", 1, 4, waits=(0, 0, 40, 40), arrivals=(0, 0, 10, 10))]
        s = summarize(rows, "base")["s"]["base"]
        self.assertEqual((s["mean_wait_ns"], s["mean_wait_ow"]), (0.0, 4.0))

    def test_summarize_uses_sample_standard_deviation(self):
        rows = [row("base", 1, 10), row("base", 2, 20), row("ag", 1, 5), row("ag", 2, 25)]
        s = summarize(rows, "base")["s"]
        self.assertAlmostEqual(s["ag"]["mean_wait"], 15.0)
        self.assertAlmostEqual(s["ag"]["mean_wait_std"], 200 ** 0.5)  # sample std of 5 and 25
        self.assertAlmostEqual(s["ag"]["improvement_std"], 0.75 / 2 ** 0.5)  # of 0.5 and -0.25
        self.assertEqual((s["base"]["mean_wait_std"], s["base"]["improvement_std"]), (200 ** 0.5 / 2, 0.0))

    def test_summarize_single_seed_has_zero_spread(self):
        s = summarize([row("base", 1, 10), row("ag", 1, 5)], "base")["s"]
        self.assertEqual((s["ag"]["mean_wait_std"], s["ag"]["improvement_std"]), (0.0, 0.0))

    def test_summarize_groups_scenarios_and_needs_the_baseline(self):
        rows = [row("base", 1, 10), row("ag", 1, 5),
                {**row("base", 1, 4), "scenario": "t"}, {**row("ag", 1, 6), "scenario": "t"}]
        s = summarize(rows, "base")
        self.assertEqual(set(s), {"s", "t"})
        self.assertAlmostEqual(s["s"]["ag"]["improvement"], 0.5)
        self.assertAlmostEqual(s["t"]["ag"]["improvement"], -0.5)
        with self.assertRaises(ValueError):
            summarize(rows, "fehlt")

    def test_pick_median_run(self):
        self.assertEqual(pick_median_run({1: 0.1, 2: 0.3, 3: 0.2}), 3)
        self.assertEqual(pick_median_run({4: 0.1, 2: 0.3}), 2)

    def test_pick_median_run_ties_ignore_float_noise(self):
        # median 0.55: 0.4 and 0.7 are equally far away
        self.assertEqual(pick_median_run({7: 0.7, 3: 0.1, 5: 0.4, 9: 1.0}), 5)
        self.assertEqual(pick_median_run({5: 0.4}), 5)

    def test_seed_sets_disjoint(self):
        low, high = EPISODE_SEED_RANGE
        self.assertFalse(set(VALIDATION_SEEDS) & set(TEST_SEEDS))
        self.assertTrue(all(not low <= s < high for s in VALIDATION_SEEDS + TEST_SEEDS + TRAINING_RUN_SEEDS))

    def test_evaluate_covers_every_controller_scenario_and_seed(self):
        calls = []

        def factory(name):
            calls.append(name)
            return FixedTimeAgent(10)

        other = Scenario("other", "Anders", 60, ((60, (0.1, 0.1, 0.4, 0.4)),))
        rows = evaluate({"fest": factory, "regel": lambda name: GapOutAgent()},
                        {"short": SHORT, "other": other}, (1, 2, 3))
        self.assertEqual(len(rows), 2 * 2 * 3)
        self.assertEqual(sorted(calls), ["other"] * 3 + ["short"] * 3)  # one fresh controller per episode
        first = rows[0]
        self.assertEqual((first["controller"], first["scenario"], first["seed"]), ("fest", "short", 1))
        self.assertEqual(first["mean_wait"], run_episode(FixedTimeAgent(10), SHORT, 1).mean_wait)
        self.assertEqual({"lane_max_wait", "guard_interventions", "total_wait", "lane_total_wait",
                          "lane_arrived"} - set(first), set())
        self.assertEqual({(r["controller"], r["scenario"], r["seed"]) for r in rows},
                         {(c, s, k) for c in ("fest", "regel") for s in ("short", "other") for k in (1, 2, 3)})

    def test_summary_markdown_is_german_and_marks_the_demo_agent(self):
        text = summary_markdown(hand_made_summary(), "tagesplan", 2, (2000, 2001, 2002))
        self.assertIn("| Szenario | Steuerung | Mittlere Wartezeit (s)", text)
        self.assertIn("Demo-Agent: `agent_run2`", text)
        self.assertEqual(text.count("| normal |"), 5)
        self.assertIn("30,0 ± 3,0", text)

    def test_summary_markdown_shows_directions_counts_and_scenario_labels(self):
        summary = hand_made_summary()
        summary["rushhour_ns"]["agent_run1"].update(
            improvement=0.55, improvement_std=0.046, win_rate=0.96, wins=48, guard_interventions=0.04,
            mean_wait_ns=6.31, mean_wait_ow=9.44, max_wait_ns=22, max_wait_ow=68)
        text = summary_markdown(summary, "tagesplan", 2, tuple(range(2000, 2050)), labels=LABELS)
        self.assertIn("| Szenario | Steuerung | Mittlere Wartezeit (s) | Verbesserung | Gewinnquote "
                      "| Ø Wartezeit Nord/Süd (s) | Ø Wartezeit Ost/West (s) "
                      "| Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) "
                      "| Schutz-Eingriffe (Ø je Episode) |", text)
        self.assertIn("| Rushhour Nord–Süd | agent_run1 | 21,0 ± 2,0 | 55,0 % ± 4,6 | 96 % (48 von 50) "
                      "| 6,3 | 9,4 | 22 | 68 | 0,04 |", text)
        self.assertIn("| Normaler Verkehr | tagesplan | 30,0 ± 3,0 | – | – | 31,0 | 29,0 | 80 | 40 | 0,00 |", text)
        self.assertNotIn("| normal |", text)
        demo_line = next(line for line in text.splitlines() if line.startswith("Demo-Agent:"))
        self.assertIn("`agent_run2`", demo_line)
        self.assertIn("Median", demo_line)
        self.assertIn("Rushhour Nord–Süd", demo_line)
        self.assertNotIn("mittleren Verbesserung", text)

    def test_plot_without_matplotlib_explains_the_extra(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(sys.modules, {"matplotlib": None}):
            with self.assertRaisesRegex(RuntimeError, r"pip install -e \.\[analysis\]"):
                plot_fairness(hand_made_summary(), Path(d, "x.png"))

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_plots_write_png(self):
        curves = {1: [(0, 40.0), (10, 30.0), (20, 25.0)], 2: [(0, 42.0), (10, 28.0), (20, 22.0)],
                  3: [(0, 38.0), (10, 33.0), (20, 27.0)]}
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d, "lernkurve.png"), Path(d, "wartezeit.png"), Path(d, "fairness.png")]
            plot_learning_curves(curves, 29.0, paths[0])
            plot_mean_wait(hand_made_summary(), paths[1])
            plot_fairness(hand_made_summary(), str(paths[2]))
            for path in paths:
                self.assertTrue(path.exists(), path)
                self.assertGreater(path.stat().st_size, 1000, path)
                self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_controllers_differ_by_hatch_and_label_not_only_by_colour(self):
        import matplotlib.pyplot as plt
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(plt, "close", wraps=plt.close) as close:
                plot_mean_wait(hand_made_summary(runs=5), Path(d, "x.png"))
            legend = close.call_args[0][0].axes[0].get_legend()
            handles, labels = legend.legend_handles, [t.get_text() for t in legend.get_texts()]
            self.assertEqual(len(labels), 8)
            self.assertEqual(len(set(labels)), 8)
            self.assertEqual(len({h.get_hatch() or "" for h in handles}), 8)  # tagesplan plain, rest patterned

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_mean_wait_figure_names_error_bars_and_scenarios(self):
        import matplotlib.pyplot as plt
        with tempfile.TemporaryDirectory() as d, mock.patch.object(plt, "close", wraps=plt.close) as close:
            plot_mean_wait(hand_made_summary(), Path(d, "x.png"), labels=LABELS)
        ax = close.call_args[0][0].axes[0]
        self.assertIn("Fehlerbalken: Standardabweichung über die 50 Test-Seeds", ax.get_title())
        self.assertNotIn("Balken: Streuung", ax.get_title())
        self.assertEqual([t.get_text() for t in ax.get_xticklabels()], ["Normaler Verkehr", "Rushhour Nord–Süd"])

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_fairness_figure_shows_both_directions_per_controller(self):
        import matplotlib.pyplot as plt
        summary = hand_made_summary(runs=5)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(plt, "close", wraps=plt.close) as close:
            plot_fairness(summary, Path(d, "x.png"), labels=LABELS, max_wait=90)
        fig = close.call_args[0][0]
        self.assertEqual([ax.get_title() for ax in fig.axes], ["Normaler Verkehr", "Rushhour Nord–Süd"])
        for ax, scenario in zip(fig.axes, summary):
            ticks = [t.get_text() for t in ax.get_xticklabels()]
            self.assertEqual(len(set(ticks)), 8)  # every controller is named on the axis, not told apart by colour
            north_south, east_west = ax.containers
            self.assertEqual([bar.get_height() for bar in north_south],
                             [summary[scenario][c]["max_wait_ns"] for c in summary[scenario]])
            self.assertEqual([bar.get_height() for bar in east_west],
                             [summary[scenario][c]["max_wait_ow"] for c in summary[scenario]])
            self.assertIn(90, [line.get_ydata()[0] for line in ax.get_lines()])  # the guard threshold is drawn
        legend = fig.legends[0]
        labels = [t.get_text() for t in legend.get_texts()]
        self.assertEqual(labels[:2], ["Nord/Süd", "Ost/West"])
        ns, ow = legend.legend_handles[:2]
        self.assertNotEqual(ns.get_hatch() or "", ow.get_hatch() or "")  # directions differ by pattern too
        self.assertNotEqual(tuple(ns.get_facecolor()), tuple(ow.get_facecolor()))

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_learning_curve_baseline_differs_by_linestyle_and_marker(self):
        import matplotlib.pyplot as plt
        with tempfile.TemporaryDirectory() as d, mock.patch.object(plt, "close", wraps=plt.close) as close:
            plot_learning_curves({1: [(0, 40.0), (10, 30.0)], 2: [(0, 42.0), (10, 28.0)]}, 29.0, Path(d, "x.png"))
        lines = close.call_args[0][0].axes[0].get_lines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(len({(line.get_linestyle(), line.get_marker()) for line in lines}), 2)


if __name__ == "__main__":
    unittest.main()
