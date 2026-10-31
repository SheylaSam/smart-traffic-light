import random
import unittest

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

PHASED = Scenario("t", "Test", 10, ((5, (0, 0, 1, 0)), (10, (0, 0, 0, 1))))


class ScenarioTests(unittest.TestCase):
    def test_builtin_scenarios(self):
        s = load_scenarios()
        self.assertEqual(set(s), {"normal", "rushhour_ns", "rushhour_ow"})
        self.assertEqual(s["rushhour_ns"].rates_at(0), (0.33, 0.33, 0.09, 0.09))
        self.assertEqual(s["normal"].duration, 3600)

    def test_invalid_scenarios_rejected(self):
        for phases in ((), ((5, (0, 0, 0, 0)),), ((10, (2, 0, 0, 0)),), ((6, (0,) * 4), (6, (0,) * 4))):
            with self.assertRaises(ValueError):
                Scenario("x", "x", 10, phases)

    def test_jitter_stays_within_spread(self):
        base = load_scenarios()["rushhour_ns"]
        j = base.jittered(random.Random(1), 0.15)
        for a, b in zip(base.rates_at(0), j.rates_at(0)):
            self.assertLessEqual(abs(b - a), 0.15 * a + 1e-12)

    def test_truncated(self):
        self.assertEqual(PHASED.truncated(7).phases, ((5, (0, 0, 1, 0)), (7, (0, 0, 0, 1))))


class EnvTests(unittest.TestCase):
    def test_rates_follow_phases_and_truncate(self):
        env = TrafficEnv(PHASED, SimulationConfig((0, 0, 0, 0)))
        env.reset(0)
        for t in range(10):
            _, _, terminated, truncated, _ = env.step(0)
            self.assertFalse(terminated)
            self.assertEqual(truncated, t == 9)
        self.assertEqual(env.intersection.queues, [0, 0, 5, 5])
        with self.assertRaises(RuntimeError):
            env.step(0)

    def test_step_requires_reset_and_reports_info(self):
        env = TrafficEnv(PHASED, SimulationConfig((0, 0, 0, 0)))
        with self.assertRaises(RuntimeError):
            env.step(0)
        observation, info = env.reset(0)
        self.assertEqual(observation, env.intersection.observe())
        self.assertEqual(info, {"elapsed": 0, "guard_interventions": 0})
        *_, info = env.step(0)
        self.assertEqual(info, {"elapsed": 1, "guard_interventions": 0})
        env.reset(0)
        self.assertEqual(env.intersection.elapsed, 0)

    def test_arrivals_identical_across_controllers_with_phases(self):
        scenario = load_scenarios()["rushhour_ns"].jittered(random.Random(4)).truncated(600)
        hold, switch, fixed = (TrafficEnv(scenario) for _ in range(3))
        for e in (hold, switch, fixed):
            e.reset(1000)
        agent = FixedTimeAgent(16)
        for _ in range(600):
            hold.step(0); switch.step(1)
            fixed.step(agent.act(fixed.intersection.observe()))
            self.assertEqual(hold.intersection.arrived, switch.intersection.arrived)
            self.assertEqual(hold.intersection.arrived, fixed.intersection.arrived)


if __name__ == "__main__":
    unittest.main()
