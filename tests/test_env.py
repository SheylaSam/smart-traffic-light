import random
import unittest

from smart_traffic.agents.actuated import GapOutAgent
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
        three_phases = Scenario("drei", "Drei Phasen", 600, (
            (200, (0.33, 0.33, 0.09, 0.09)), (400, (0.09, 0.09, 0.33, 0.33)), (600, (0.13,) * 4)))
        scenario = three_phases.jittered(random.Random(4))
        controllers = {"halten": lambda obs: 0, "wechseln": lambda obs: 1,
                       "tagesplan": FixedTimeAgent(15).act, "faustregel": GapOutAgent().act}
        envs = {name: TrafficEnv(scenario) for name in controllers}
        observations = {name: env.reset(1000)[0] for name, env in envs.items()}
        history = []
        for second in range(600):
            arrived = {}
            for name, env in envs.items():
                observations[name], *_ = env.step(controllers[name](observations[name]))
                world = env.intersection  # per approach: whoever arrived has either left or still queues
                arrived[name] = tuple(d + q for d, q in zip(world.lane_departed, world.queues))
            self.assertEqual(len(set(arrived.values())), 1, f"Sekunde {second}: {arrived}")
            history.append(arrived["halten"])
        self.assertEqual(len({env.intersection.departed for env in envs.values()}), 4)  # controllers did differ
        bounds = [(0, 0, 0, 0), history[199], history[399], history[599]]
        north_heavy, east_heavy, even = (tuple(b - a for a, b in zip(start, end))
                                         for start, end in zip(bounds, bounds[1:]))
        self.assertGreater(north_heavy[0] + north_heavy[1], 2 * (north_heavy[2] + north_heavy[3]))  # phases act
        self.assertGreater(east_heavy[2] + east_heavy[3], 2 * (east_heavy[0] + east_heavy[1]))
        self.assertLess(sum(even), sum(north_heavy))


if __name__ == "__main__":
    unittest.main()
