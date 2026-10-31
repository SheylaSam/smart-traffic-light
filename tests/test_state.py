import tempfile
import unittest
from pathlib import Path

from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.agents.state import elapsed_bin, encode_state, queue_bin
from smart_traffic.simulation.intersection import Observation


class StateTests(unittest.TestCase):
    def test_queue_bins(self):
        cases = {0: 0, 1: 1, 2: 1, 3: 2, 5: 2, 6: 3, 9: 3, 10: 4, 14: 4, 15: 5, 24: 5, 25: 6, 100: 6}
        for n, b in cases.items():
            self.assertEqual(queue_bin(n), b)

    def test_elapsed_bins(self):
        self.assertEqual([elapsed_bin(t, 5) for t in (0, 4, 5, 14, 15, 29, 30, 99)], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_state_is_relative_to_green_axis(self):
        a = Observation((2, 1, 8, 8), 0, 10, 0)
        b = Observation((8, 8, 2, 1), 1, 10, 0)
        self.assertEqual(encode_state(a, 5), (2, 5, 1, 0))
        self.assertEqual(encode_state(a, 5), encode_state(b, 5))
        self.assertEqual(encode_state(Observation((0,) * 4, 0, 0, 2), 5)[3], 1)


class PersistenceTests(unittest.TestCase):
    def test_roundtrip_preserves_decisions_and_unknown_states(self):
        agent = QLearningAgent(alpha=0.2, gamma=0.9, epsilon=0.3)
        agent.q[(1, 2, 1, 0)] = [-3.0, -1.5]
        agent.q[(0, 0, 0, 1)] = [-0.5, -0.5]
        with tempfile.TemporaryDirectory() as d:
            agent.save(Path(d) / "q.json")
            loaded = QLearningAgent.load(Path(d) / "q.json")
        self.assertEqual(dict(loaded.q), dict(agent.q))
        self.assertEqual((loaded.alpha, loaded.gamma, loaded.epsilon), (0.2, 0.9, 0.3))
        self.assertEqual(loaded.act((1, 2, 1, 0), training=False), 1)
        self.assertEqual(loaded.q_values((6, 6, 3, 0)), (0.0, 0.0))
        loaded.act((6, 6, 3, 0), training=False)
        self.assertNotIn((6, 6, 3, 0), loaded.q)


if __name__ == "__main__":
    unittest.main()
