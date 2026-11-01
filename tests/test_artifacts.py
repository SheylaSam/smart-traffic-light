import json
from pathlib import Path
import tempfile
import unittest

from smart_traffic.evaluation.artifacts import qtable_path, read_curve, read_manifest, read_plans

MANIFEST = {"runs": [1], "episodes": 5, "checkpoints": [0, 5], "episode_seconds": None,
            "eval_scenario": "rushhour_ns", "eval_seeds": [1000]}


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.models = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_manifest_and_plans_are_read(self):
        (self.models / "training.json").write_text(json.dumps(MANIFEST))
        (self.models / "plans.json").write_text(json.dumps({"tagesplan": {"green_ns": 15, "green_ow": 15}}))
        self.assertEqual(read_manifest(self.models), MANIFEST)
        self.assertEqual(read_plans(self.models)["tagesplan"]["green_ns"], 15)

    def test_missing_manifest_and_plans_name_path_and_next_step(self):
        for read, name, hint in ((read_manifest, "training.json", "smart-traffic train"),
                                 (read_plans, "plans.json", "smart-traffic tune")):
            with self.assertRaises(FileNotFoundError) as caught:
                read(self.models)
            self.assertIn(str(self.models / name), str(caught.exception))
            self.assertIn("fehlt", str(caught.exception))
            self.assertIn(hint, str(caught.exception))

    def test_incomplete_manifest_is_reported(self):
        (self.models / "training.json").write_text(json.dumps({"runs": [1]}))
        with self.assertRaises(FileNotFoundError) as caught:
            read_manifest(self.models)
        self.assertIn(str(self.models / "training.json"), str(caught.exception))
        self.assertIn("unvollständig", str(caught.exception))
        self.assertIn("episodes", str(caught.exception))

    def test_qtable_path_is_zero_padded_and_must_exist(self):
        with self.assertRaises(FileNotFoundError) as caught:
            qtable_path(self.models, 3, 50)
        self.assertIn(str(self.models / "run3" / "q_ep0050.json"), str(caught.exception))
        self.assertIn("fehlt", str(caught.exception))
        (self.models / "run3").mkdir()
        (self.models / "run3" / "q_ep0050.json").write_text("{}")
        self.assertEqual(qtable_path(self.models, 3, 50), self.models / "run3" / "q_ep0050.json")

    def test_curve_is_a_list_of_pairs(self):
        (self.models / "run2").mkdir()
        (self.models / "run2" / "curve.json").write_text(json.dumps([[0, 41.5], [50, 30.25]]))
        self.assertEqual(read_curve(self.models, 2), [(0, 41.5), (50, 30.25)])
        with self.assertRaises(FileNotFoundError) as caught:
            read_curve(self.models, 7)
        self.assertIn(str(self.models / "run7" / "curve.json"), str(caught.exception))
        self.assertIn("fehlt", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
