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


def row(c, seed, wait, lanes=(1, 2, 3, 4), guard=0):
    return {"controller": c, "scenario": "s", "seed": seed, "mean_wait": wait,
            "lane_max_wait": list(lanes), "guard_interventions": guard}


def hand_made_summary(runs=2):
    def entry(wait, std, longest):
        return {"mean_wait": wait, "mean_wait_std": std, "improvement": 0.0, "improvement_std": 0.0,
                "win_rate": 0.0, "max_lane_wait": longest, "guard_interventions": 0.0}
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
        self.assertEqual((s["base"]["improvement"], s["base"]["win_rate"]), (0.0, 0.0))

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
        self.assertEqual({"lane_max_wait", "guard_interventions", "total_wait"} - set(first), set())
        self.assertEqual({(r["controller"], r["scenario"], r["seed"]) for r in rows},
                         {(c, s, k) for c in ("fest", "regel") for s in ("short", "other") for k in (1, 2, 3)})

    def test_summary_markdown_is_german_and_marks_the_demo_agent(self):
        text = summary_markdown(hand_made_summary(), "tagesplan", 2, (2000, 2001, 2002))
        self.assertIn("| Szenario | Steuerung | Mittlere Wartezeit (s)", text)
        self.assertIn("Demo-Agent: `agent_run2`", text)
        self.assertEqual(text.count("| normal |"), 5)
        self.assertIn("30,0 ± 3,0", text)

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
            for plot in (plot_mean_wait, plot_fairness):
                with mock.patch.object(plt, "close", wraps=plt.close) as close:
                    plot(hand_made_summary(runs=5), Path(d, "x.png"))
                legend = close.call_args[0][0].axes[0].get_legend()
                handles, labels = legend.legend_handles, [t.get_text() for t in legend.get_texts()]
                self.assertEqual(len(labels), 8)
                self.assertEqual(len(set(labels)), 8)
                self.assertEqual(len({h.get_hatch() or "" for h in handles}), 8)  # tagesplan plain, rest patterned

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
