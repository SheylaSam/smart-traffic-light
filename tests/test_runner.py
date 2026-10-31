import unittest

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.evaluation.seeds import EPISODE_SEED_RANGE, TEST_SEEDS, TRAINING_RUN_SEEDS, VALIDATION_SEEDS
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

NO_RULES = SimulationConfig((0, 0, 0, 0), max_green=10**6, max_wait=10**6, startup_loss=0)


class Hold:
    def act(self, obs):
        return 0


class RunnerTests(unittest.TestCase):
    def test_waiting_vehicles_count_at_horizon(self):
        scenario = Scenario("s", "S", 10, ((10, (0, 0, 1, 0)),))
        m = run_episode(Hold(), scenario, 0, NO_RULES)
        self.assertEqual((m.arrived, m.departed, m.residual_queue), (10, 0, 10))
        self.assertEqual(m.total_wait, 55)
        self.assertAlmostEqual(m.mean_wait, 5.5)
        self.assertEqual(m.p95_wait, 10)
        self.assertEqual(m.lane_max_wait, (0, 0, 10, 0))

    def test_lane_waits_and_arrivals_include_waiting_vehicles(self):
        # one arrival per second on Nord and Ost, Nord/Süd stays green, 2 s startup loss:
        # Nord: v1..v8 depart after 2 s each, v9 and v10 still wait 2 s and 1 s -> 8 * 2 + 2 + 1 = 19
        # Ost: never green, waits 10, 9, ..., 1 -> 55
        rules = SimulationConfig((0, 0, 0, 0), max_green=10**6, max_wait=10**6, startup_loss=2)
        m = run_episode(Hold(), Scenario("s", "S", 10, ((10, (1, 0, 1, 0)),)), 0, rules)
        self.assertEqual(m.lane_total_wait, (19, 0, 55, 0))
        self.assertEqual(m.lane_arrived, (10, 0, 10, 0))
        self.assertEqual((m.total_wait, m.arrived), (74, 20))
        self.assertEqual(m.lane_max_wait, (2, 0, 10, 0))

    def test_same_seed_same_metrics(self):
        s = load_scenarios()["normal"].truncated(300)
        self.assertEqual(run_episode(FixedTimeAgent(10), s, 1000), run_episode(FixedTimeAgent(10), s, 1000))

    def test_no_arrivals_gives_zero_metrics(self):
        m = run_episode(Hold(), Scenario("s", "S", 5, ((5, (0, 0, 0, 0)),)), 0, NO_RULES)
        self.assertEqual((m.arrived, m.total_wait, m.mean_wait, m.p95_wait, m.residual_queue), (0, 0, 0.0, 0.0, 0))

    def test_p95_is_nearest_rank(self):
        # one arrival per second in lane 2 under Hold: waits 1..20, rank ceil(0.95 * 20) = 19
        m = run_episode(Hold(), Scenario("s", "S", 20, ((20, (0, 0, 1, 0)),)), 0, NO_RULES)
        self.assertEqual(m.p95_wait, 19)

    def test_as_dict_lists_all_fields(self):
        m = run_episode(Hold(), Scenario("s", "S", 10, ((10, (0, 0, 1, 0)),)), 0, NO_RULES)
        self.assertEqual(set(m.as_dict()), {"mean_wait", "total_wait", "p95_wait", "lane_max_wait",
                                            "guard_interventions", "departed", "residual_queue", "arrived",
                                            "lane_total_wait", "lane_arrived"})
        self.assertEqual(m.as_dict()["total_wait"], 55)


class SeedTests(unittest.TestCase):
    def test_seed_sets_never_overlap(self):
        low, high = EPISODE_SEED_RANGE
        sets = [set(VALIDATION_SEEDS), set(TEST_SEEDS), set(TRAINING_RUN_SEEDS)]
        self.assertEqual((len(VALIDATION_SEEDS), len(TEST_SEEDS), len(TRAINING_RUN_SEEDS)), (20, 50, 5))
        for i, a in enumerate(sets):
            self.assertTrue(all(not low <= s < high for s in a))
            for b in sets[i + 1:]:
                self.assertFalse(a & b)


if __name__ == "__main__":
    unittest.main()
