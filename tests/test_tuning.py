from dataclasses import FrozenInstanceError
import unittest
from unittest import mock

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.evaluation.tuning import DAY_WEIGHTS, FixedPlan, plan_score, tune_fixed_plan
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

ASYM = {"a": Scenario("a", "A", 600, ((600, (0.4, 0.4, 0.05, 0.05)),))}
TWO = {"a": Scenario("a", "A", 200, ((200, (0.3, 0.3, 0.1, 0.1)),)),
       "b": Scenario("b", "B", 200, ((200, (0.1, 0.1, 0.3, 0.3)),))}


def recording(score):
    calls = []

    def fake(green_ns, green_ow, *args, **kwargs):
        calls.append((green_ns, green_ow))
        return score(green_ns, green_ow)

    return fake, calls


class TuningTests(unittest.TestCase):
    def test_asymmetric_demand_gets_longer_main_green(self):
        plan = tune_fixed_plan(ASYM, {"a": 1.0}, (1000, 1001), coarse_step=10, refine_radius=2)
        self.assertGreater(plan.green_ns, plan.green_ow)
        self.assertAlmostEqual(plan.score, plan_score(plan.green_ns, plan.green_ow, ASYM, {"a": 1.0}, (1000, 1001)))

    def test_deterministic_and_validated(self):
        args = (ASYM, {"a": 1.0}, (1000,))
        self.assertEqual(tune_fixed_plan(*args, coarse_step=20, refine_radius=1),
                         tune_fixed_plan(*args, coarse_step=20, refine_radius=1))
        with self.assertRaises(ValueError):
            tune_fixed_plan(ASYM, {"b": 1.0}, (1000,))

    def test_day_weights_cover_the_standard_scenarios(self):
        self.assertEqual(DAY_WEIGHTS, {"normal": 0.75, "rushhour_ns": 0.125, "rushhour_ow": 0.125})
        self.assertEqual(sum(DAY_WEIGHTS.values()), 1.0)
        self.assertLessEqual(set(DAY_WEIGHTS), set(load_scenarios()))

    def test_plan_score_is_weighted_mean_over_seeds(self):
        seeds, weights = (1000, 1001), {"a": 0.25, "b": 0.75}
        mean = {name: sum(run_episode(FixedTimeAgent(12, 20), s, seed).mean_wait for seed in seeds) / len(seeds)
                for name, s in TWO.items()}
        self.assertAlmostEqual(plan_score(12, 20, TWO, weights, seeds), 0.25 * mean["a"] + 0.75 * mean["b"])
        self.assertAlmostEqual(plan_score(12, 20, TWO, {"a": 1.0}, seeds), mean["a"])

    def test_ties_prefer_short_cycle_then_small_ns_and_no_pair_is_simulated_twice(self):
        fake, calls = recording(lambda ns, ow: float(max(0, 30 - ns - ow)))  # zero from cycle 30 upwards
        with mock.patch("smart_traffic.evaluation.tuning.plan_score", fake):
            plan = tune_fixed_plan(ASYM, {"a": 1.0}, (1000,))
        self.assertEqual((plan.green_ns, plan.green_ow, plan.score), (5, 25, 0.0))
        self.assertEqual(len(calls), len(set(calls)))
        self.assertGreater(len(calls), 144)  # coarse grid 12 x 12 plus refinement around (5, 25)

    def test_equal_cycles_prefer_smaller_ns_even_if_found_later(self):
        # the coarse winner (25, 5) is stored first; refinement finds (21, 9) with the same cycle and score
        fake, _ = recording(lambda ns, ow: float(abs(ns + ow - 30) + (ow > 9)))
        with mock.patch("smart_traffic.evaluation.tuning.plan_score", fake):
            plan = tune_fixed_plan(ASYM, {"a": 1.0}, (1000,))
        self.assertEqual((plan.green_ns, plan.green_ow, plan.score), (21, 9, 0.0))

    def test_grid_stays_within_min_and_max_green(self):
        sim = SimulationConfig(min_green=6, max_green=17)
        fake, calls = recording(lambda ns, ow: float((17 - ns) ** 2 + (17 - ow) ** 2))
        with mock.patch("smart_traffic.evaluation.tuning.plan_score", fake):
            plan = tune_fixed_plan(ASYM, {"a": 1.0}, (1000,), sim, coarse_step=5, refine_radius=4)
        greens = {g for pair in calls for g in pair}
        self.assertEqual((min(greens), max(greens)), (6, 17))
        self.assertEqual((plan.green_ns, plan.green_ow), (17, 17))  # 17 is off the coarse grid 6, 11, 16

    def test_invalid_input_is_rejected_before_simulating(self):
        with mock.patch("smart_traffic.evaluation.tuning.run_episode", side_effect=AssertionError("simuliert")):
            with self.assertRaises(ValueError):
                tune_fixed_plan(ASYM, {"a": 0.5, "b": 0.5}, (1000,))
            with self.assertRaises(ValueError):
                tune_fixed_plan(ASYM, {"a": 1.0}, ())
            with self.assertRaises(ValueError):
                plan_score(10, 10, ASYM, {"a": 1.0}, ())
            with self.assertRaises(ValueError):
                tune_fixed_plan(ASYM, {"a": 1.0}, (1000,), coarse_step=0)
            with self.assertRaises(ValueError):
                tune_fixed_plan(ASYM, {"a": 1.0}, (1000,), refine_radius=-1)

    def test_fixed_plan_builds_controller_and_dict(self):
        plan = FixedPlan(12, 20, 3.5)
        self.assertEqual(plan.as_dict(), {"green_ns": 12, "green_ow": 20, "score": 3.5})
        agent = plan.controller()
        self.assertIsInstance(agent, FixedTimeAgent)
        self.assertEqual((agent.green_ns, agent.green_ow), (12, 20))
        with self.assertRaises(FrozenInstanceError):
            plan.green_ns = 1


if __name__ == "__main__":
    unittest.main()
