import unittest

from smart_traffic.simulation.intersection import Intersection, SimulationConfig, Vehicle


class RuleTests(unittest.TestCase):
    def test_config_rejects_invalid_rules(self):
        for kwargs in ({"max_green": 4}, {"max_wait": 0}, {"startup_loss": 5}, {"startup_loss": -1}):
            with self.assertRaises(ValueError):
                SimulationConfig(**kwargs)

    def test_startup_loss_delays_first_departure(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), startup_loss=2))
        env.lanes[0].append(Vehicle(1))
        env.step(0); env.step(0)
        self.assertEqual(env.queues[0], 1)
        env.step(0)
        self.assertEqual(env.queues[0], 0)

    def test_max_green_switches_only_when_cross_traffic_waits(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_green=8, startup_loss=0))
        for _ in range(20):
            env.step(0)
        self.assertEqual((env.green_axis, env.clearance_remaining), (0, 0))
        env.lanes[2].append(Vehicle(1))
        env.step(0)
        self.assertGreater(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 0)

    def test_wait_guard_forces_switch_and_counts(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_wait=10, startup_loss=0))
        env.lanes[2].append(Vehicle(1, waited=10))
        env.green_elapsed = 5
        env.step(0)
        self.assertGreater(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 1)

    def test_wait_guard_blocks_switch_away_from_long_waiter(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_wait=10, startup_loss=4))
        env.lanes[0].extend([Vehicle(1, waited=12), Vehicle(2, waited=12)])
        env.lanes[2].append(Vehicle(3, waited=3))
        env.green_elapsed = 0
        for _ in range(5):
            env.step(0)
        env.step(1)
        self.assertEqual(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 1)

    def test_blocked_requests_count_once_per_green_phase(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_wait=10, startup_loss=0))
        env.lanes[0].extend(Vehicle(i, waited=20) for i in range(1, 11))  # long waiters keep green on N/S
        env.lanes[2].append(Vehicle(99, waited=3))
        env.green_elapsed = 5
        for _ in range(4):  # the controller asks four times in a row, the guard refuses every time
            env.step(1)
            self.assertEqual(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 1)
        env.lanes[0].clear()
        env.lanes[2][0].waited = 10  # now the red side has waited long enough: forced switch, counted once more
        env.step(0)
        self.assertGreater(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 2)
        env.step(0); env.step(0)
        self.assertEqual((env.green_axis, env.clearance_remaining), (1, 0))
        env.lanes[2].extend(Vehicle(i, waited=20) for i in range(100, 110))
        env.lanes[0].append(Vehicle(200, waited=3))
        env.green_elapsed = 5
        for _ in range(3):  # a new green phase may count a refused request again, once
            env.step(1)
            self.assertEqual(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 3)

    def test_wait_guard_bounds_adversarial_controller(self):
        favor_major = lambda e: 0 if e.green_axis == 0 else int(e.green_elapsed >= 5)
        for seed in (0, 1, 2):
            env = Intersection(SimulationConfig((0.33, 0.33, 0.09, 0.09)), seed)
            for _ in range(3600):
                env.step(favor_major(env))
            self.assertLessEqual(max(env.lane_max_wait), 105)
            self.assertGreater(env.guard_interventions, 0)

    def test_reasonable_plan_never_triggers_guard(self):
        env = Intersection(SimulationConfig((0.33, 0.33, 0.09, 0.09)), 3)
        for _ in range(3600):
            env.step(int(env.green_elapsed >= 16))
        self.assertEqual(env.guard_interventions, 0)

    def test_arrival_rates_can_change_per_step(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0)))
        env.arrival_rates = [0, 0, 1, 0]
        env.step(0)
        self.assertEqual(env.queues, [0, 0, 1, 0])

    def test_all_waits_includes_waiting_vehicles(self):
        env = Intersection(SimulationConfig((0, 0, 1, 0), startup_loss=0))
        for _ in range(3):
            env.step(0)
        self.assertEqual(sorted(env.all_waits()), [1, 2, 3])
        self.assertEqual(env.lane_max_wait, [0, 0, 3, 0])

    def test_lane_max_wait_keeps_episode_maximum_after_departure(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), startup_loss=0))
        env.lanes[0].append(Vehicle(1, waited=7))
        env.step(0)
        self.assertEqual(env.queues[0], 0)
        self.assertEqual(env.lane_max_wait[0], 7)
        env.lanes[0].append(Vehicle(2, waited=3))
        env.step(0)
        self.assertEqual(env.lane_max_wait[0], 7)


if __name__ == "__main__":
    unittest.main()
