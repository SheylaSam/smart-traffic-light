import unittest

from smart_traffic.agents.actuated import GapOutAgent
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.agents.state import encode_state
from smart_traffic.simulation.intersection import Observation


class ControllerTests(unittest.TestCase):
    def test_fixed_plan_per_axis(self):
        agent = FixedTimeAgent(20, 8)
        self.assertEqual(agent.act(Observation((0,) * 4, 0, 19, 0)), 0)
        self.assertEqual(agent.act(Observation((0,) * 4, 0, 20, 0)), 1)
        self.assertEqual(agent.act(Observation((0,) * 4, 1, 8, 0)), 1)
        self.assertEqual(agent.act(Observation((0,) * 4, 1, 30, 2)), 0)
        self.assertEqual(FixedTimeAgent(12).act(Observation((0,) * 4, 1, 12, 0)), 1)

    def test_fixed_plan_validates_both_greens(self):
        with self.assertRaises(ValueError):
            FixedTimeAgent(0)
        with self.assertRaises(ValueError):
            FixedTimeAgent(15, 0)

    def test_gap_out(self):
        rule = GapOutAgent()
        self.assertEqual(rule.act(Observation((0, 0, 3, 0), 0, 9, 0)), 1)
        self.assertEqual(rule.act(Observation((1, 0, 3, 0), 0, 9, 0)), 0)
        self.assertEqual(rule.act(Observation((0, 0, 0, 0), 0, 9, 0)), 0)
        self.assertEqual(rule.act(Observation((4, 0, 0, 0), 1, 9, 0)), 1)

    def test_learned_controller_is_greedy(self):
        agent = QLearningAgent(epsilon=1.0)
        obs = Observation((0, 0, 5, 5), 0, 10, 0)
        agent.q[encode_state(obs, 5)] = [-9.0, -2.0]
        ctrl = LearnedController(agent, 5)
        self.assertEqual([ctrl.act(obs) for _ in range(20)], [1] * 20)
        self.assertEqual(ctrl.q_values(obs), (-9.0, -2.0))


if __name__ == "__main__":
    unittest.main()
