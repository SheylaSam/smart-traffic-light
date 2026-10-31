import unittest
from smart_traffic.simulation.intersection import Intersection, SimulationConfig, Vehicle
from smart_traffic.agents.q_learning import QLearningAgent


class IntersectionTests(unittest.TestCase):
    def test_switch_respects_minimum_green_and_clearance(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), min_green=2, clearance=2, startup_loss=0))
        env.step(1)
        self.assertEqual(env.green_axis, 0)
        env.step(1)
        for i, lane in enumerate(env.lanes):
            lane.append(Vehicle(i + 1))
        env.step(1)
        self.assertEqual(env.queues, [1, 1, 1, 1])
        env.step(1)
        self.assertEqual(env.queues, [1, 1, 1, 1])
        self.assertEqual(env.green_axis, 1)
        env.step(0)
        self.assertEqual(env.queues, [1, 1, 0, 0])

    def test_conservation_and_arrivals_independent_of_actions(self):
        a, b = Intersection(seed=7), Intersection(seed=7)
        for _ in range(100):
            a.step(0)
            b.step(1)
            self.assertEqual(a.arrived, b.arrived)
            for env in (a, b):
                self.assertEqual(env.arrived, env.departed + sum(env.queues))
                self.assertTrue(all(q >= 0 for q in env.queues))

    def test_reward_matches_waiting(self):
        env = Intersection(SimulationConfig((1, 1, 1, 1), startup_loss=0))
        _, reward = env.step(0)
        self.assertEqual(reward, -2)
        self.assertEqual(env.total_wait, 2)


class LearningTests(unittest.TestCase):
    def test_bootstrap_and_terminal_target(self):
        agent = QLearningAgent(alpha=0.5, gamma=0.9)
        agent.q["next"] = [10.0, 2.0]
        agent.update("start", 0, 1, "next")
        self.assertAlmostEqual(agent.q["start"][0], 5.0)
        agent.update("terminal", 0, 1, "next", terminated=True)
        self.assertAlmostEqual(agent.q["terminal"][0], 0.5)
