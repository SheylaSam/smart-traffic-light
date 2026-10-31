from dataclasses import replace
import unittest
from unittest import mock

from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.simulation.intersection import Observation
from smart_traffic.simulation.scenarios import Scenario
from smart_traffic.training.loop import TrainingConfig, epsilon_at, train

ALTERNATING = Scenario("alt", "Alt", 300, tuple(
    (60 * (i + 1), (0, 0, 0.5, 0.5) if i % 2 == 0 else (0.5, 0.5, 0, 0)) for i in range(5)))
TINY = TrainingConfig(episodes=3, checkpoints=(0, 2, 3), eval_every=1, eval_scenario="alt", eval_seeds=(1000,))


class TrainingTests(unittest.TestCase):
    def test_epsilon_schedule(self):
        cfg = TrainingConfig(episodes=11)
        self.assertEqual(epsilon_at(cfg, 0), 1.0)
        self.assertAlmostEqual(epsilon_at(cfg, 5), 0.525)
        self.assertAlmostEqual(epsilon_at(cfg, 10), 0.05)

    def test_training_is_deterministic(self):
        a = train(TINY, 7, {"alt": ALTERNATING})
        b = train(TINY, 7, {"alt": ALTERNATING})
        self.assertEqual(dict(a.agent.q), dict(b.agent.q))
        self.assertEqual(a.curve, b.curve)
        self.assertEqual([k for k, _ in a.curve], [0, 1, 2, 3])

    def test_evaluation_does_not_change_training(self):
        cfg = replace(TINY, episodes=5, checkpoints=(), eval_every=5)
        sparse = train(cfg, 7, {"alt": ALTERNATING})
        dense = train(replace(cfg, eval_every=1), 7, {"alt": ALTERNATING})
        self.assertEqual(dict(sparse.agent.q), dict(dense.agent.q))
        self.assertEqual([k for k, _ in sparse.curve], [0, 5])
        self.assertEqual(sparse.curve[-1], dense.curve[-1])

    def test_checkpoints(self):
        seen = []
        train(TINY, 7, {"alt": ALTERNATING}, on_checkpoint=lambda k, ag: seen.append((k, len(ag.q))))
        self.assertEqual([k for k, _ in seen], [0, 2, 3])
        self.assertEqual(seen[0][1], 0)

    def test_truncation_is_not_terminal(self):
        flags = []
        original = QLearningAgent.update
        def spy(self, *args, terminated=False):
            flags.append(terminated)
            return original(self, *args, terminated=terminated)
        with mock.patch.object(QLearningAgent, "update", spy):
            train(TINY, 7, {"alt": ALTERNATING})
        self.assertEqual(len(flags), 3 * 300)
        self.assertFalse(any(flags))

    def test_learns_to_switch_toward_waiting_traffic(self):
        cfg = TrainingConfig(episodes=40, checkpoints=(), eval_every=40, eval_scenario="alt", eval_seeds=(1000,))
        result = train(cfg, 3, {"alt": ALTERNATING})
        ctrl = LearnedController(result.agent, 5)
        self.assertEqual(ctrl.act(Observation((0, 0, 5, 5), 0, 10, 0)), 1)
