"""Experiment 2: additive extensions must not change Lauf 1, and the new parts must do what the plan says."""
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None

from smart_traffic.agents.dqn import MLP, DQNAgent, DQNConfig, DQNController, features
from smart_traffic.agents.state import encode_state, encode_state_wait, wait_bin
from smart_traffic.experiments.variants import FAIRNESS_THRESHOLD, VARIANTS, fairness_penalty, train_dqn
from smart_traffic.simulation.intersection import Intersection, Observation, SimulationConfig
from smart_traffic.simulation.scenarios import load_scenarios


class ObservationTest(unittest.TestCase):
    def test_old_constructor_still_works(self):
        obs = Observation((1, 2, 3, 4), 0, 7, 0)
        self.assertEqual(obs.oldest_wait, (0, 0, 0, 0))

    def test_oldest_wait_is_front_vehicle(self):
        world = Intersection(SimulationConfig(arrival_rates=(0, 0, 1, 0)), seed=1)
        for _ in range(10):
            obs, _ = world.step(0)  # Nord–Süd green, east lane fills up
        self.assertEqual(obs.oldest_wait[2], world.lanes[2][0].waited)
        self.assertGreater(obs.oldest_wait[2], 0)
        self.assertEqual(obs.oldest_wait[0], 0)


class StateTest(unittest.TestCase):
    def test_wait_bins(self):
        self.assertEqual([wait_bin(s) for s in (0, 14, 15, 29, 30, 44, 45, 300)], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_wait_state_extends_lauf1_state(self):
        obs = Observation((2, 0, 5, 1), 0, 9, 0, (4, 0, 50, 12))
        self.assertEqual(encode_state_wait(obs, 5), encode_state(obs, 5) + (3,))
        flipped = Observation((2, 0, 5, 1), 1, 9, 0, (40, 0, 50, 12))
        self.assertEqual(encode_state_wait(flipped, 5)[-1], 2)  # red axis is Nord–Süd now: 40 s


class PenaltyTest(unittest.TestCase):
    def test_penalty_counts_vehicles_over_threshold(self):
        world = Intersection(SimulationConfig(arrival_rates=(0, 0, 1, 1)), seed=3)
        for _ in range(FAIRNESS_THRESHOLD + 5):
            world.step(0)
        over = world.count_waiting_longer_than(FAIRNESS_THRESHOLD)
        self.assertGreater(over, 0)
        self.assertEqual(fairness_penalty(2.0)(world), -2.0 * over)

    def test_variants_as_in_plan(self):
        self.assertEqual(VARIANTS["A"].episodes, 2000)
        self.assertIsNone(VARIANTS["A"].shaping())
        self.assertIsNone(VARIANTS["W"].shaping())
        self.assertEqual((VARIANTS["F2"].penalty, VARIANTS["F10"].penalty), (2.0, 10.0))
        self.assertEqual(VARIANTS["D"].episodes, 300)


@unittest.skipUnless(np, "numpy fehlt: pip install -e .[exp2]")
class DQNTest(unittest.TestCase):
    def test_backprop_matches_finite_differences(self):
        rng = np.random.default_rng(0)
        net = MLP(7, 16, 2, rng)
        x, g = rng.normal(size=(5, 7)), rng.normal(size=(5, 2))
        grads = net.gradients(x, g)
        for k, p in enumerate(net.params):
            idx = tuple(int(rng.integers(0, s)) for s in p.shape)
            old = p[idx]
            p[idx] = old + 1e-6
            plus = (net.forward(x) * g).sum()
            p[idx] = old - 1e-6
            minus = (net.forward(x) * g).sum()
            p[idx] = old
            self.assertAlmostEqual(grads[k][idx], (plus - minus) / 2e-6, places=5)

    def test_features_are_relative_to_green_axis(self):
        a = features(Observation((1, 2, 3, 4), 0, 10, 0), 5)
        b = features(Observation((3, 4, 1, 2), 1, 10, 0), 5)
        np.testing.assert_allclose(a, b)

    def test_save_load_keeps_greedy_policy(self):
        config = replace(DQNConfig(), episodes=2, warmup=500, target_every=200, buffer_size=2000)
        variant = replace(VARIANTS["D"], config=config)
        scenarios = {k: s.truncated(300) for k, s in load_scenarios().items()}
        with tempfile.TemporaryDirectory() as tmp:
            curve = train_dqn(variant, 1, scenarios, Path(tmp), log=lambda m: None)
            self.assertEqual(curve[-1][0], 2)
            loaded = DQNAgent.load(Path(tmp) / "q_ep0002.json")
        obs = Observation((3, 0, 8, 2), 0, 12, 0)
        controller = DQNController(loaded, 5)
        self.assertIn(controller.act(obs), (0, 1))
        self.assertEqual(controller.act(obs), controller.act(obs))  # greedy is deterministic


if __name__ == "__main__":
    unittest.main()
