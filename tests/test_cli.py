from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.cli import main
from smart_traffic.evaluation.compare import pick_median_run
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.simulation.scenarios import load_scenarios

QUICK = ["--episode-seconds", "120", "--max-seeds", "2"]
SHORT = ["--episode-seconds", "60", "--max-seeds", "1"]
TINY = ["--coarse-step", "30", *SHORT]


def quiet(argv):
    with redirect_stdout(io.StringIO()):
        main(argv)


def fails(argv):
    err = io.StringIO()
    try:
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            main(argv)
    except SystemExit as stop:
        return stop.code, err.getvalue()
    raise AssertionError("SystemExit erwartet")


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.models = cls.tmp.name
        quiet(["tune", "--out", f"{cls.models}/plans.json", "--coarse-step", "20", *QUICK])
        quiet(["train", "--runs", "1", "2", "--episodes", "2", "--checkpoints", "0", "2", "--out", cls.models, *QUICK])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cli_pipeline_end_to_end(self):
        d = self.models
        plans = json.loads(Path(d, "plans.json").read_text())
        self.assertEqual(plans["seeds"], [1000, 1001])
        self.assertEqual(plans["weights"], {"normal": 0.75, "rushhour_ns": 0.125, "rushhour_ow": 0.125})
        self.assertEqual(set(plans["best"]), {"normal", "rushhour_ns", "rushhour_ow"})
        self.assertEqual(set(plans["tagesplan"]), {"green_ns", "green_ow", "score"})
        self.assertTrue(Path(d, "run1", "q_ep0002.json").exists())
        quiet(["evaluate", "--models", d, "--out", f"{d}/eval", *QUICK])
        summary = json.loads(Path(d, "eval", "summary.json").read_text())
        self.assertIn(summary["demo_run"], (1, 2))
        self.assertEqual(summary["baseline"], "tagesplan")
        self.assertEqual(summary["seeds"], [2000, 2001])
        self.assertEqual(summary["episode_seconds"], 120)
        self.assertIsInstance(summary["curve_baseline"], float)
        self.assertEqual(set(summary["summary"]["normal"]),
                         {"tagesplan", "bester_plan", "faustregel", "agent_run1", "agent_run2"})
        rows = json.loads(Path(d, "eval", "rows.json").read_text())
        self.assertEqual({r["seed"] for r in rows}, {2000, 2001})
        self.assertEqual(len(rows), 5 * 3 * 2)

    def test_train_writes_padded_checkpoints_and_curve_pairs(self):
        self.assertEqual(sorted(p.name for p in Path(self.models, "run2").iterdir()),
                         ["curve.json", "q_ep0000.json", "q_ep0002.json"])
        curve = json.loads(Path(self.models, "run2", "curve.json").read_text())
        self.assertEqual([episode for episode, _ in curve], [0, 2])
        self.assertTrue(all(isinstance(wait, float) for _, wait in curve))

    def test_evaluate_summary_runs_and_demo_run(self):
        quiet(["evaluate", "--models", self.models, "--out", f"{self.models}/eval2", *QUICK])
        summary = json.loads(Path(self.models, "eval2", "summary.json").read_text())
        table = summary["summary"]
        self.assertEqual(set(summary["runs"]), {"1", "2"})
        self.assertEqual(summary["runs"]["2"], {name: table[name]["agent_run2"] for name in table})
        improvements = {seed: table["rushhour_ns"][f"agent_run{seed}"]["improvement"] for seed in (1, 2)}
        self.assertEqual(summary["demo_run"], pick_median_run(improvements))
        self.assertEqual(table["rushhour_ns"]["tagesplan"]["improvement"], 0.0)

    def test_evaluate_loads_a_fresh_agent_per_episode(self):
        with mock.patch.object(QLearningAgent, "load", wraps=QLearningAgent.load) as load:
            quiet(["evaluate", "--models", self.models, "--out", f"{self.models}/eval3", *QUICK])
        self.assertEqual(load.call_count, 2 * 3 * 2)  # runs x scenarios x seeds

    def test_evaluate_passes_tagesplan_baseline_to_learning_curve_figure(self):
        d = self.models
        with mock.patch("smart_traffic.cli.plot_learning_curves") as curves, \
                mock.patch("smart_traffic.cli.plot_mean_wait") as wait, \
                mock.patch("smart_traffic.cli.plot_fairness") as fair:
            quiet(["evaluate", "--models", d, "--out", f"{d}/eval4", "--figures", f"{d}/figs/nested",
                   "--episode-seconds", "60", "--max-seeds", "1"])  # differs from training, baseline must not
        plan = json.loads(Path(d, "plans.json").read_text())["tagesplan"]
        scenario = load_scenarios()["rushhour_ns"].truncated(120)
        tagesplan = FixedTimeAgent(plan["green_ns"], plan["green_ow"])
        waits = [run_episode(tagesplan, scenario, s).mean_wait for s in (1000, 1001)]
        (given_curves, baseline_wait, path), _ = curves.call_args
        self.assertAlmostEqual(baseline_wait, sum(waits) / 2)
        saved = json.loads(Path(d, "eval4", "summary.json").read_text())
        self.assertEqual(saved["curve_baseline"], baseline_wait)  # one value for figure and replay export
        self.assertEqual(saved["seeds"], [2000])
        self.assertEqual(saved["episode_seconds"], 60)
        self.assertEqual(sorted(given_curves), [1, 2])
        self.assertEqual([episode for episode, _ in given_curves[1]], [0, 2])
        self.assertEqual(Path(path), Path(d, "figs", "nested", "lernkurve.png"))
        self.assertEqual(Path(wait.call_args[0][1]), Path(d, "figs", "nested", "wartezeit.png"))
        self.assertEqual(Path(fair.call_args[0][1]), Path(d, "figs", "nested", "fairness.png"))
        labels = {"normal": "Normaler Verkehr", "rushhour_ns": "Rushhour Nord–Süd", "rushhour_ow": "Rushhour Ost–West"}
        self.assertEqual(wait.call_args.kwargs["labels"], labels)  # German labels from the scenario files
        self.assertEqual(fair.call_args.kwargs["labels"], labels)
        self.assertEqual(fair.call_args.kwargs["max_wait"], 90)
        text = Path(d, "figs", "nested", "summary.md").read_text(encoding="utf-8")
        self.assertIn("Demo-Agent", text)
        self.assertIn("| Rushhour Nord–Süd |", text)
        self.assertIn("von 1)", text)  # win count next to the win rate, one seed here

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_evaluate_writes_real_figures(self):
        figures = Path(self.models, "real")
        quiet(["evaluate", "--models", self.models, "--out", f"{self.models}/eval5", "--figures", str(figures), *QUICK])
        for name in ("lernkurve.png", "wartezeit.png", "fairness.png"):
            self.assertGreater(figures.joinpath(name).stat().st_size, 1000)
        self.assertTrue(figures.joinpath("summary.md").exists())

    def test_output_directories_are_created(self):
        with tempfile.TemporaryDirectory() as d:
            quiet(["tune", "--out", f"{d}/a/b/plans.json", *TINY])
            self.assertTrue(Path(d, "a", "b", "plans.json").exists())
            quiet(["train", "--runs", "3", "--episodes", "1", "--checkpoints", "1", "--out", f"{d}/c/d",
                   "--episode-seconds", "60", "--max-seeds", "1"])
            self.assertTrue(Path(d, "c", "d", "run3", "q_ep0001.json").exists())

    def test_max_seeds_takes_the_first_of_each_list(self):
        plans = json.loads(Path(self.models, "plans.json").read_text())
        self.assertEqual(plans["seeds"], [1000, 1001])
        with tempfile.TemporaryDirectory() as d:
            quiet(["tune", "--out", f"{d}/plans.json", *TINY])
            self.assertEqual(json.loads(Path(d, "plans.json").read_text())["seeds"], [1000])

    def test_train_gets_truncated_scenarios_and_first_eval_seeds(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("smart_traffic.cli.train") as fake:
            fake.return_value.curve = [(0, 1.0)]
            quiet(["train", "--runs", "4", "--episodes", "1", "--checkpoints", "0", "--out", d, *QUICK])
            config, seed, scenarios = fake.call_args[0]
            self.assertEqual((config.eval_seeds, seed), ((1000, 1001), 4))
            self.assertEqual({s.duration for s in scenarios.values()}, {120})
            quiet(["train", "--runs", "4", "--episodes", "1", "--checkpoints", "0", "--out", d])
            self.assertEqual(fake.call_args[0][0].eval_seeds, (1000, 1001, 1002))

    def copy_models(self, d: str) -> Path:
        target = Path(d, "models")
        target.mkdir()
        for name in ("plans.json", "training.json"):
            shutil.copy(Path(self.models, name), target / name)
        for run in ("run1", "run2"):
            shutil.copytree(Path(self.models, run), target / run)
        return target

    def test_evaluate_ignores_stale_runs_and_checkpoints(self):
        with tempfile.TemporaryDirectory() as d:
            clean = Path(d, "clean")
            quiet(["evaluate", "--models", self.models, "--out", str(clean), *QUICK])
            models = self.copy_models(d)
            shutil.copytree(models / "run1", models / "run9")  # leftover run, not in training.json
            untrained = {"alpha": 0.1, "gamma": 0.98, "epsilon": 0.0, "q": []}
            (models / "run1" / "q_ep9999.json").write_text(json.dumps(untrained))  # leftover, higher checkpoint
            stale = Path(d, "stale")
            quiet(["evaluate", "--models", str(models), "--out", str(stale), *QUICK])
            for name in ("rows.json", "summary.json"):
                self.assertEqual(stale.joinpath(name).read_text(), clean.joinpath(name).read_text())
            self.assertEqual(set(json.loads(stale.joinpath("summary.json").read_text())["runs"]), {"1", "2"})

    def test_evaluate_needs_every_listed_qtable_and_curve(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            models.joinpath("run2", "q_ep0002.json").unlink()
            code, err = fails(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            self.assertEqual(code, 2)
            self.assertIn("q_ep0002.json", err)
            self.assertIn("fehlt", err)
            self.assertFalse(Path(d, "eval").exists())
            shutil.copy(self.models + "/run2/q_ep0002.json", models / "run2" / "q_ep0002.json")
            models.joinpath("run1", "curve.json").unlink()
            code, err = fails(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            self.assertEqual(code, 2)
            self.assertIn("curve.json", err)
            self.assertFalse(Path(d, "eval").exists())

    def test_train_always_saves_the_final_agent_and_writes_the_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            quiet(["train", "--runs", "3", "--episodes", "3", "--checkpoints", "0", "1", "--out", d, *SHORT])
            self.assertEqual(sorted(p.name for p in Path(d, "run3").iterdir()),
                             ["curve.json", "q_ep0000.json", "q_ep0001.json", "q_ep0003.json"])
            self.assertEqual(json.loads(Path(d, "training.json").read_text()), {
                "runs": [3], "episodes": 3, "checkpoints": [0, 1, 3], "episode_seconds": 60,
                "eval_scenario": "rushhour_ns", "eval_seeds": [1000]})
            quiet(["train", "--runs", "4", "--episodes", "1", "--checkpoints", "1", "0", "--out", d])  # replaces it
            manifest = json.loads(Path(d, "training.json").read_text())
            self.assertEqual((manifest["runs"], manifest["checkpoints"]), ([4], [0, 1]))
            self.assertIsNone(manifest["episode_seconds"])
            self.assertEqual(manifest["eval_seeds"], [1000, 1001, 1002])

    def test_short_training_keeps_the_default_checkpoints_that_fit(self):
        with tempfile.TemporaryDirectory() as d:
            quiet(["train", "--runs", "3", "--episodes", "20", "--out", d, *SHORT])  # no --checkpoints given
            self.assertEqual(sorted(p.name for p in Path(d, "run3").iterdir()),
                             ["curve.json", "q_ep0000.json", "q_ep0020.json"])
            self.assertEqual(json.loads(Path(d, "training.json").read_text())["checkpoints"], [0, 20])
            with mock.patch("smart_traffic.cli.train") as fake:
                fake.return_value.curve = [(0, 1.0)]
                for episodes, expected in ((60, (0, 50, 60)), (500, (0, 50, 500))):
                    quiet(["train", "--runs", "4", "--episodes", str(episodes), "--out", d, *SHORT])
                    self.assertEqual(fake.call_args[0][0].checkpoints, expected)
            self.assertEqual(fails(["train", "--episodes", "20", "--checkpoints", "50", "--out", d])[0], 2)

    def test_unfinished_training_leaves_no_manifest(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("smart_traffic.cli.train", side_effect=KeyboardInterrupt):
            Path(d, "training.json").write_text("{}")
            with self.assertRaises(KeyboardInterrupt):
                quiet(["train", "--runs", "4", "--episodes", "1", "--checkpoints", "0", "--out", d, *SHORT])
            self.assertFalse(Path(d, "training.json").exists())

    def test_invalid_training_arguments_are_rejected_in_german(self):
        base = ["train", "--out", self.models, "--episode-seconds", "60"]
        code, err = fails([*base, "--episodes", "10", "--checkpoints", "0", "11"])
        self.assertEqual(code, 2)
        self.assertIn("--checkpoints", err)
        self.assertIn("zwischen 0 und 10", err)
        self.assertEqual(fails([*base, "--checkpoints", "-1"])[0], 2)
        self.assertEqual(fails([*base, "--episodes", "0"])[0], 2)
        self.assertEqual(fails(["train", "--runs", "--out", self.models])[0], 2)

    def test_invalid_common_options_are_rejected(self):
        self.assertEqual(fails(["tune", "--max-seeds", "0"])[0], 2)
        code, err = fails(["tune", "--episode-seconds", "99999", "--out", f"{self.models}/never.json"])
        self.assertEqual(code, 2)
        self.assertIn("Kürzen", err)
        self.assertFalse(Path(self.models, "never.json").exists())

    def test_evaluate_without_tuned_plans_or_training_explains_what_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            code, err = fails(["evaluate", "--models", d, "--out", f"{d}/eval", *QUICK])
            self.assertEqual(code, 2)
            self.assertIn("plans.json", err)
            Path(d, "plans.json").write_text(Path(self.models, "plans.json").read_text())
            code, err = fails(["evaluate", "--models", d, "--out", f"{d}/eval", *QUICK])
            self.assertEqual(code, 2)
            self.assertIn("training.json", err)
            self.assertIn("smart-traffic train", err)

    def test_evaluate_writes_the_curve_baseline_without_figures(self):
        d = self.models
        quiet(["evaluate", "--models", d, "--out", f"{d}/eval6", *QUICK])
        saved = json.loads(Path(d, "eval6", "summary.json").read_text())
        plan = json.loads(Path(d, "plans.json").read_text())["tagesplan"]
        scenario = load_scenarios()["rushhour_ns"].truncated(120)  # the training's own setting, not this evaluation's
        waits = [run_episode(FixedTimeAgent(plan["green_ns"], plan["green_ow"]), scenario, s).mean_wait
                 for s in (1000, 1001)]
        self.assertAlmostEqual(saved["curve_baseline"], sum(waits) / 2)
        quiet(["evaluate", "--models", d, "--out", f"{d}/eval7", "--episode-seconds", "60", "--max-seeds", "1"])
        other = json.loads(Path(d, "eval7", "summary.json").read_text())
        self.assertEqual(other["curve_baseline"], saved["curve_baseline"])
        self.assertEqual((other["seeds"], other["episode_seconds"]), ([2000], 60))
        quiet(["evaluate", "--models", d, "--out", f"{d}/eval8", "--max-seeds", "1", "--episode-seconds", "300"])
        self.assertEqual(json.loads(Path(d, "eval8", "summary.json").read_text())["episode_seconds"], 300)

    def test_export_replays_writes_four_files(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            quiet(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            out = Path(d, "nested", "replays")
            quiet(["export-replays", "--models", str(models), "--evaluation", f"{d}/eval", "--out", str(out),
                   "--seconds", "30"])
            self.assertEqual(sorted(p.name for p in out.iterdir()), [f"kapitel-{n}.json" for n in (1, 2, 3, 4)])
            for number in (1, 2, 3, 4):
                text = out.joinpath(f"kapitel-{number}.json").read_text(encoding="utf-8")
                chapter = json.loads(text)
                self.assertEqual(chapter["chapter"], number)
                self.assertEqual(chapter["duel"][0]["replay"]["seconds"], 30)
                self.assertEqual(text, json.dumps(chapter, separators=(",", ":"), ensure_ascii=False))  # compact

    def test_export_replays_defaults_to_the_presentation_length(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("smart_traffic.cli.build_chapters", return_value=[]) as fake:
            quiet(["export-replays", "--out", d])
            self.assertEqual(fake.call_args.kwargs["seconds"], 900)
            self.assertEqual(Path(fake.call_args[0][0]), Path("models"))
            self.assertEqual(Path(fake.call_args[0][1]), Path("outputs/evaluation"))

    def test_export_replays_needs_evaluation(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            code, err = fails(["export-replays", "--models", str(models), "--evaluation", f"{d}/eval",
                               "--out", f"{d}/replays"])
            self.assertEqual(code, 2)
            self.assertIn("evaluate", err)
            self.assertIn("summary.json", err)
            self.assertFalse(Path(d, "replays").exists())

    def test_export_replays_refuses_a_stale_evaluation(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            quiet(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            shutil.copytree(models / "run2", models / "run3")
            manifest = json.loads(models.joinpath("training.json").read_text())
            manifest["runs"].append(3)
            models.joinpath("training.json").write_text(json.dumps(manifest))  # trained again, not evaluated again
            code, err = fails(["export-replays", "--models", str(models), "--evaluation", f"{d}/eval",
                               "--out", f"{d}/replays", "--seconds", "30"])
            self.assertEqual(code, 2)
            self.assertIn("summary.json", err)  # the stale run list is named, not just any usage error
            self.assertIn("smart-traffic evaluate", err)
            self.assertFalse(Path(d, "replays").exists())

    def test_export_replays_refuses_plans_tuned_again_after_evaluate(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            quiet(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            evaluated = json.loads(models.joinpath("plans.json").read_text())["tagesplan"]
            quiet(["tune", "--out", str(models / "plans.json"), "--coarse-step", "30", *QUICK])
            self.assertNotEqual(json.loads(models.joinpath("plans.json").read_text())["tagesplan"], evaluated)
            code, err = fails(["export-replays", "--models", str(models), "--evaluation", f"{d}/eval",
                               "--out", f"{d}/replays", "--seconds", "30"])
            self.assertEqual(code, 2)
            self.assertIn("tagesplan", err)  # the controller whose episode no longer matches is named
            self.assertIn("passt nicht zu rows.json – erneut `smart-traffic evaluate` ausführen", err)
            self.assertFalse(Path(d, "replays").exists())

    def test_export_replays_without_training_names_the_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            code, err = fails(["export-replays", "--models", d, "--evaluation", d, "--out", f"{d}/replays"])
            self.assertEqual(code, 2)
            self.assertIn("fehlt", err)
            self.assertEqual(fails(["export-replays", "--seconds", "0"])[0], 2)

    def test_build_widget_from_export(self):
        with tempfile.TemporaryDirectory() as d:
            models = self.copy_models(d)
            quiet(["evaluate", "--models", str(models), "--out", f"{d}/eval", *QUICK])
            quiet(["export-replays", "--models", str(models), "--evaluation", f"{d}/eval", "--out", f"{d}/replays",
                   "--seconds", "30"])
            out = Path(d, "site", "widget")
            quiet(["build-widget", "--replays", f"{d}/replays", "--out", str(out)])
            self.assertEqual(sorted(p.name for p in out.iterdir()), [f"kapitel-{n}.html" for n in (1, 2, 3, 4)])
            for number in (1, 2, 3, 4):
                path = out / f"kapitel-{number}.html"
                self.assertLess(path.stat().st_size, 1_000_000)
                html = path.read_text(encoding="utf-8")
                data = html.split('<script id="replay-data" type="application/json">', 1)[1].split("</script>", 1)[0]
                chapter = json.loads(Path(d, "replays", f"kapitel-{number}.json").read_text(encoding="utf-8"))
                self.assertEqual(json.loads(data), chapter)

    def test_build_widget_defaults_to_the_documented_folders(self):
        with mock.patch("smart_traffic.cli.write_widgets", return_value=[]) as fake:
            quiet(["build-widget"])
        self.assertEqual([Path(p) for p in fake.call_args[0]], [Path("outputs/replays"), Path("docs/widget")])

    def test_build_widget_needs_exported_replays(self):
        with tempfile.TemporaryDirectory() as d:
            code, err = fails(["build-widget", "--replays", d, "--out", f"{d}/widget"])
            self.assertEqual(code, 2)
            self.assertIn("kapitel-*.json", err)  # the missing input is named, not just any usage error
            self.assertIn("smart-traffic export-replays", err)
            self.assertFalse(Path(d, "widget").exists())

    def test_simulate_keeps_old_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["simulate", "--steps", "50", "--seed", "42"])
        result = json.loads(out.getvalue())
        self.assertEqual(result["controller"], "fixed_time")
        self.assertEqual(result["steps"], 50)
        self.assertEqual(set(result), {"controller", "steps", "seed", "arrived", "departed", "remaining_queues",
                                       "total_wait_vehicle_seconds", "mean_departed_wait_seconds", "max_wait_seconds"})
        self.assertEqual(fails(["simulate", "--steps", "0"])[0], 2)


if __name__ == "__main__":
    unittest.main()
