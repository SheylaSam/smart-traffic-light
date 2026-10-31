from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.cli import main
from smart_traffic.evaluation.compare import pick_median_run
from smart_traffic.replay.chapters import CHAPTERS, LABELS, REPLAY_SECONDS, ExportError, build_chapters, demo_seed
from smart_traffic.replay.record import record_episode
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import load_scenarios

RULES = {"min_green": 5, "clearance": 3, "max_green": 60, "max_wait": 90, "startup_loss": 2}
QUICK = ["--episode-seconds", "120", "--max-seeds", "2"]
MISMATCH = "passt nicht zu rows.json – erneut `smart-traffic evaluate` ausführen"


def quick_pipeline(d):  # tune -> train -> evaluate, short episodes and two seeds
    main(["tune", "--out", f"{d}/plans.json", "--coarse-step", "20", *QUICK])
    main(["train", "--runs", "1", "2", "--episodes", "2", "--checkpoints", "0", "1", "--out", d, *QUICK])
    main(["evaluate", "--models", d, "--out", f"{d}/eval", *QUICK])


def read(d, *parts):
    return json.loads(Path(d, *parts).read_text())


class ChapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = cls.tmp.name
        with redirect_stdout(io.StringIO()):
            quick_pipeline(cls.d)
        cls.chapters = build_chapters(Path(cls.d), Path(cls.d, "eval"), seconds=60)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_four_chapters_with_fixed_texts(self):
        self.assertEqual([c["chapter"] for c in self.chapters], [1, 2, 3, 4])
        self.assertEqual([c["scenario"]["name"] for c in self.chapters],
                         ["normal", "rushhour_ns", "rushhour_ns", "rushhour_ns"])
        self.assertEqual(self.chapters[1]["title"], "Rushhour")
        self.assertEqual(self.chapters[1]["seed"], self.chapters[3]["seed"])

    def test_texts_and_labels_are_verbatim(self):
        self.assertEqual(REPLAY_SECONDS, 900)
        self.assertEqual([c["title"] for c in CHAPTERS],
                         ["Normaler Verkehr", "Rushhour", "Die Ampel lernt", "Fairness & Ergebnis"])
        self.assertEqual([c["number"] for c in CHAPTERS], [1, 2, 3, 4])
        self.assertEqual(CHAPTERS[0]["caption"], "Gleichmässiger Verkehr aus allen Richtungen. Schon hier gibt die "
                                                  "feste Ampel immer wieder Grün, obwohl drüben niemand kommt.")
        self.assertEqual(CHAPTERS[1]["caption"], "Nord–Süd ist voll. Achte auf „Grün für niemanden“: Die feste Ampel "
                                                  "gibt der leeren Querstrasse oft Grün, die lernende viel seltener.")
        self.assertEqual(CHAPTERS[2]["caption"], "Derselbe Rushhour-Verkehr – die lernende Ampel nach 0, 50 und 500 "
                                                  "Trainingsepisoden.")
        self.assertEqual(CHAPTERS[3]["caption"], "Wer zahlt den Preis? Längste Wartezeit je Richtung und das "
                                                  "Ergebnis über alle Testläufe.")
        self.assertEqual([c["scenario"] for c in CHAPTERS], ["normal", "rushhour_ns", "rushhour_ns", "rushhour_ns"])
        self.assertEqual(LABELS, {"tagesplan": "Feste Ampel (Tagesplan)",
                                  "bester_plan": "Bester fester Plan (je Szenario)",
                                  "faustregel": "Faustregel (verkehrsabhängig)", "agent": "Lernende Ampel"})
        for chapter, fixed in zip(self.chapters, CHAPTERS):
            self.assertEqual((chapter["title"], chapter["caption"]), (fixed["title"], fixed["caption"]))

    def test_demo_seed_is_median_seed(self):
        rows = read(self.d, "eval", "rows.json")
        demo = read(self.d, "eval", "summary.json")["demo_run"]
        self.assertEqual(self.chapters[1]["seed"], demo_seed(rows, "rushhour_ns", f"agent_run{demo}"))
        self.assertEqual(self.chapters[0]["seed"], demo_seed(rows, "normal", f"agent_run{demo}"))
        self.assertEqual(self.chapters[2]["seed"], self.chapters[1]["seed"])

    def test_replay_reproduces_evaluated_episode(self):
        full = build_chapters(Path(self.d), Path(self.d, "eval"), seconds=10_000)
        rows = read(self.d, "eval", "rows.json")
        demo = read(self.d, "eval", "summary.json")["demo_run"]
        c = full[1]
        self.assertEqual(c["seconds"], 120)
        want = {(r["controller"]): r["total_wait"] for r in rows
                if r["scenario"] == "rushhour_ns" and r["seed"] == c["seed"]}
        self.assertEqual(c["duel"][0]["replay"]["total_wait"][-1], want["tagesplan"])
        self.assertEqual(c["duel"][1]["replay"]["total_wait"][-1], want[f"agent_run{demo}"])

    def test_duel_replays_are_the_recorded_window_of_the_evaluated_episode(self):
        plan = read(self.d, "plans.json")["tagesplan"]
        demo = read(self.d, "eval", "summary.json")["demo_run"]
        table, sim = Path(self.d, f"run{demo}", "q_ep0002.json"), SimulationConfig()
        for chapter in self.chapters:
            scenario = load_scenarios()[chapter["scenario"]["name"]].truncated(120)  # as evaluate ran it
            controllers = (FixedTimeAgent(plan["green_ns"], plan["green_ow"]),
                           LearnedController(QLearningAgent.load(table), sim.min_green))
            for duel, controller in zip(chapter["duel"], controllers):
                want = record_episode(controller, scenario, chapter["seed"], sim, 60)
                self.assertEqual(duel["replay"], want)
                self.assertEqual(list(duel["replay"]), list(want))  # same key order, same bytes in the export

    def test_refuses_rows_that_the_episodes_do_not_reproduce(self):
        path = Path(self.d, "eval", "rows.json")
        original = path.read_text()
        demo = read(self.d, "eval", "summary.json")["demo_run"]
        seed = self.chapters[1]["seed"]
        for controller, field in (("tagesplan", "total_wait"), (f"agent_run{demo}", "guard_interventions")):
            rows = json.loads(original)
            for row in rows:
                if (row["controller"], row["scenario"], row["seed"]) == (controller, "rushhour_ns", seed):
                    row[field] += 1
            path.write_text(json.dumps(rows))
            try:
                with self.assertRaises(ExportError) as caught:
                    build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
                for part in ("rushhour_ns", f"Seed {seed}", controller, MISMATCH):
                    self.assertIn(part, str(caught.exception))
            finally:
                path.write_text(original)

    def test_refuses_an_agent_trained_again_with_the_same_run_seeds(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d, "work")
            shutil.copytree(self.d, work)
            with redirect_stdout(io.StringIO()):  # same runs, so the run list in summary.json still matches
                main(["train", "--runs", "1", "2", "--episodes", "3", "--checkpoints", "0", "1", "--out", str(work),
                      *QUICK])
            demo = read(work, "eval", "summary.json")["demo_run"]
            with self.assertRaises(ExportError) as caught:
                build_chapters(work, work / "eval", seconds=60)
            self.assertIn(f"agent_run{demo}", str(caught.exception))
            self.assertIn(MISMATCH, str(caught.exception))

    def test_chapter_extras(self):
        c3, c4 = self.chapters[2], self.chapters[3]
        self.assertEqual([k["episodes"] for k in c3["checkpoints"]], [0, 1, 2])
        self.assertEqual(c3["curve"]["episodes"][0], 0)
        self.assertIn("baseline", c3["curve"])
        self.assertEqual([r["key"] for r in c4["results"]["rows"]], ["tagesplan", "bester_plan", "faustregel", "agent"])
        self.assertEqual(self.chapters[0]["duel"][0]["replay"]["seconds"], 60)
        self.assertIn("q", self.chapters[0]["duel"][1]["replay"])

    def test_chapter_schema_is_exact(self):
        base = {"chapter", "title", "caption", "scenario", "seed", "n_seeds", "selection", "seconds", "rules",
                "hour", "duel"}
        extra = [set(), set(), {"checkpoints", "curve"}, {"results"}]
        for chapter, more in zip(self.chapters, extra):
            self.assertEqual(set(chapter), base | more)
            self.assertEqual(set(chapter["scenario"]), {"name", "label"})
            self.assertEqual(chapter["rules"], RULES)
            self.assertEqual(set(chapter["hour"]),
                             {"seconds", "tagesplan", "agent", "improvement", "wins", "n_seeds", "seed_improvement"})
            self.assertEqual(chapter["hour"]["seconds"], 120)  # the episode evaluate ran, here cut to 120 s
            self.assertEqual([d["key"] for d in chapter["duel"]], ["tagesplan", "agent"])
            self.assertEqual([d["label"] for d in chapter["duel"]],
                             [LABELS["tagesplan"], LABELS["agent"]])
            self.assertEqual(set(chapter["duel"][0]), {"key", "label", "replay"})
            self.assertEqual(set(chapter["duel"][1]), {"key", "label", "episodes", "replay"})
            self.assertEqual(chapter["duel"][1]["episodes"], 2)
            self.assertNotIn("q", chapter["duel"][0]["replay"])
            self.assertEqual(chapter["seconds"], 60)
        self.assertEqual(self.chapters[0]["scenario"], {"name": "normal", "label": "Normaler Verkehr"})
        self.assertEqual(self.chapters[1]["scenario"], {"name": "rushhour_ns", "label": "Rushhour Nord–Süd"})

    def test_chapters_are_plain_json(self):
        self.assertEqual(json.loads(json.dumps(self.chapters)), self.chapters)

    def test_selection_text_and_counts(self):
        seeds = read(self.d, "eval", "summary.json")["seeds"]
        self.assertEqual(seeds, [2000, 2001])
        for chapter in self.chapters:
            self.assertEqual(chapter["n_seeds"], 2)
            self.assertIn(chapter["seed"], seeds)
            self.assertEqual(chapter["selection"], f"Typischer Lauf: Seed {chapter['seed']}, Verbesserung am "
                                                   "nächsten am Median von 2 Testläufen")

    def test_hour_numbers_come_from_the_summary_and_the_paired_demo_seed(self):
        data = read(self.d, "eval", "summary.json")
        rows = read(self.d, "eval", "rows.json")
        agent = f"agent_run{data['demo_run']}"
        for chapter in self.chapters:
            name, hour = chapter["scenario"]["name"], chapter["hour"]
            table = data["summary"][name]
            self.assertEqual(hour["tagesplan"], table["tagesplan"]["mean_wait"])
            self.assertEqual(hour["agent"], table[agent]["mean_wait"])
            self.assertEqual(hour["improvement"], table[agent]["improvement"])
            self.assertEqual((hour["wins"], hour["n_seeds"]), (table[agent]["wins"], table[agent]["n_seeds"]))
            by = {r["controller"]: r["mean_wait"] for r in rows
                  if r["scenario"] == name and r["seed"] == chapter["seed"]}
            self.assertAlmostEqual(hour["seed_improvement"], 1 - by[agent] / by["tagesplan"])

    def test_checkpoints_and_curve(self):
        c3 = self.chapters[2]
        manifest = read(self.d, "training.json")
        self.assertEqual([k["episodes"] for k in c3["checkpoints"]], manifest["checkpoints"])
        for checkpoint in c3["checkpoints"]:
            self.assertEqual(set(checkpoint), {"episodes", "replay"})
            self.assertEqual(checkpoint["replay"]["seconds"], 60)
            self.assertIn("q", checkpoint["replay"])
        curves = [read(self.d, f"run{run}", "curve.json") for run in (1, 2)]
        curve = c3["curve"]
        self.assertEqual(set(curve), {"episodes", "mean", "min", "max", "baseline"})
        self.assertEqual(curve["episodes"], [0, 2])
        for i, episode in enumerate(curve["episodes"]):
            values = [dict(c)[episode] for c in curves]
            self.assertAlmostEqual(curve["mean"][i], sum(values) / 2)
            self.assertEqual((curve["min"][i], curve["max"][i]), (min(values), max(values)))
        self.assertEqual(curve["baseline"], read(self.d, "eval", "summary.json")["curve_baseline"])

    def test_results_rows_are_the_summary_rows_of_the_chapter_scenario(self):
        data = read(self.d, "eval", "summary.json")
        results = self.chapters[3]["results"]
        self.assertEqual(results["scenario"], {"name": "rushhour_ns", "label": "Rushhour Nord–Süd"})
        controllers = ["tagesplan", "bester_plan", "faustregel", f"agent_run{data['demo_run']}"]
        fields = ["mean_wait", "improvement", "wins", "n_seeds", "mean_wait_ns", "mean_wait_ow", "max_wait_ns",
                  "max_wait_ow", "guard_interventions"]
        for row, controller in zip(results["rows"], controllers):
            self.assertEqual(set(row), {"key", "label", *fields})
            self.assertEqual(row["label"], LABELS[row["key"]])
            for field in fields:
                self.assertEqual(row[field], data["summary"]["rushhour_ns"][controller][field])

    def test_every_learned_replay_loads_its_own_agent(self):
        agents, original = [], QLearningAgent.load  # references keep the ids of the loaded agents unique

        def load(path):
            agents.append(original(path))
            return agents[-1]

        with mock.patch.object(QLearningAgent, "load", side_effect=load):
            build_chapters(Path(self.d), Path(self.d, "eval"), seconds=30)
        self.assertEqual(len(agents), 4 + 3)  # one duel agent per chapter and one per checkpoint of chapter 3
        self.assertEqual(len({id(a) for a in agents}), len(agents))

    def test_replay_is_deterministic(self):
        again = build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
        self.assertEqual(again, self.chapters)

    def test_refuses_stale_evaluation(self):
        summary = Path(self.d, "eval", "summary.json")
        original = summary.read_text()
        data = json.loads(original)
        data["runs"]["9"] = data["runs"]["1"]
        summary.write_text(json.dumps(data))
        try:
            with self.assertRaises(ValueError) as caught:
                build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
            self.assertIn("evaluate", str(caught.exception))
        finally:
            summary.write_text(original)

    def test_refuses_evaluation_that_lacks_a_trained_run(self):
        summary = Path(self.d, "eval", "summary.json")
        original = summary.read_text()
        data = json.loads(original)
        del data["runs"]["2"]
        summary.write_text(json.dumps(data))
        try:
            with self.assertRaises(ValueError):
                build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
        finally:
            summary.write_text(original)

    def test_refuses_summary_from_before_the_replay_export(self):
        summary = Path(self.d, "eval", "summary.json")
        original = summary.read_text()
        for key in ("seeds", "episode_seconds", "curve_baseline"):
            data = json.loads(original)
            del data[key]
            summary.write_text(json.dumps(data))
            try:
                with self.assertRaises(ValueError) as caught:
                    build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
                self.assertIn(key, str(caught.exception))
                self.assertIn("evaluate", str(caught.exception))
            finally:
                summary.write_text(original)

    def test_missing_files_are_reported_in_german_with_their_path(self):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d, "work")
            shutil.copytree(self.d, copy)
            demo = read(self.d, "eval", "summary.json")["demo_run"]
            other = 3 - demo  # the runs are 1 and 2
            checks = [(Path("eval", "rows.json"), "evaluate"), (Path("eval", "summary.json"), "evaluate"),
                      (Path("training.json"), "train"), (Path("plans.json"), "tune"),
                      (Path(f"run{demo}", "q_ep0001.json"), "train"),  # a checkpoint the replays load
                      (Path(f"run{other}", "q_ep0002.json"), "train"),  # a final table only the evaluation used
                      (Path("run1", "curve.json"), "train")]
            for name, hint in checks:
                target = copy / name
                saved = target.read_bytes()
                target.unlink()
                try:
                    with self.assertRaises(ValueError) as caught:
                        build_chapters(copy, copy / "eval", seconds=30)
                    self.assertIn(str(target), str(caught.exception))
                    self.assertIn("fehlt", str(caught.exception))
                    self.assertIn(hint, str(caught.exception))
                finally:
                    target.write_bytes(saved)

    def test_seconds_must_be_positive(self):
        with self.assertRaises(ValueError):
            build_chapters(Path(self.d), Path(self.d, "eval"), seconds=0)


class DemoSeedTests(unittest.TestCase):
    @staticmethod
    def rows(waits):
        """waits: {seed: (tagesplan, agent)} mean waits in one scenario."""
        return [{"controller": c, "scenario": "s", "seed": seed, "mean_wait": w, "total_wait": int(w * 10)}
                for seed, pair in waits.items() for c, w in zip(("tagesplan", "agent_run1"), pair)]

    def test_picks_the_seed_whose_paired_improvement_is_closest_to_the_median(self):
        rows = self.rows({10: (10.0, 5.0), 11: (10.0, 8.0), 12: (20.0, 10.0), 13: (10.0, 9.9), 14: (10.0, 2.0)})
        gains = {10: 0.5, 11: 0.2, 12: 0.5, 13: 0.01, 14: 0.8}
        self.assertEqual(demo_seed(rows, "s", "agent_run1"), pick_median_run(gains))
        self.assertEqual(demo_seed(rows, "s", "agent_run1"), 10)

    def test_improvement_is_paired_not_pooled(self):
        # pooled means would suggest seed 2, the paired gains single out seed 1
        rows = self.rows({1: (100.0, 50.0), 2: (2.0, 2.2), 3: (2.0, 1.0)})
        self.assertEqual(demo_seed(rows, "s", "agent_run1"), 1)

    def test_other_scenarios_and_controllers_are_ignored(self):
        rows = self.rows({1: (10.0, 5.0), 2: (10.0, 9.0), 3: (10.0, 1.0)})
        rows += [{"controller": "faustregel", "scenario": "s", "seed": 1, "mean_wait": 0.1, "total_wait": 1},
                 {"controller": "tagesplan", "scenario": "other", "seed": 1, "mean_wait": 1.0, "total_wait": 1},
                 {"controller": "agent_run1", "scenario": "other", "seed": 1, "mean_wait": 9.0, "total_wait": 9}]
        self.assertEqual(demo_seed(rows, "s", "agent_run1"), 1)

    def test_custom_baseline(self):
        rows = self.rows({1: (10.0, 5.0), 2: (10.0, 9.0), 3: (10.0, 1.0)})
        for row in rows:
            row["controller"] = {"tagesplan": "plan", "agent_run1": "agent_run1"}[row["controller"]]
        self.assertEqual(demo_seed(rows, "s", "agent_run1", baseline="plan"), 1)

    def test_no_rows_is_a_german_error(self):
        with self.assertRaises(ValueError) as caught:
            demo_seed([], "s", "agent_run1")
        self.assertIn("agent_run1", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
