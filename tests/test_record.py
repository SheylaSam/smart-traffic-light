import json
import unittest

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.replay.record import first_seconds, record_episode
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

QUIET = SimulationConfig((0, 0, 0, 0), startup_loss=0)


class SwitchAt5:
    def act(self, obs):
        return int(obs.green_elapsed >= 5)


class RecordTests(unittest.TestCase):
    def test_signal_codes_follow_clearance_rule(self):
        s = Scenario("q", "Q", 12, ((12, (0, 0, 0, 0)),))
        r = record_episode(SwitchAt5(), s, 0, QUIET)
        self.assertEqual(r["signal"][:12], [0, 0, 0, 0, 0, 2, 4, 4, 1, 1, 1, 1])

    def test_columns_and_departure_bitmask(self):
        s = Scenario("d", "D", 6, ((6, (1, 0, 1, 0)),))
        r = record_episode(SwitchAt5(), s, 0, QUIET)
        self.assertEqual(r["seconds"], 6)
        self.assertEqual(len(r["queues"]), 4)
        self.assertTrue(all(len(col) == 6 for col in (*r["queues"], r["signal"], r["departures"],
                                                       r["action"], r["total_wait"], *r["max_wait"], r["guard"])))
        self.assertEqual(r["departures"][0], 0b0001)
        self.assertEqual(r["queues"][2][:3], [1, 2, 3])
        self.assertNotIn("q", r)
        json.dumps(r)

    def test_full_length_matches_run_episode(self):
        s = load_scenarios()["rushhour_ns"].truncated(600)
        r = record_episode(FixedTimeAgent(16), s, 2000)
        m = run_episode(FixedTimeAgent(16), s, 2000)
        self.assertEqual(r["total_wait"][-1], m.total_wait)
        self.assertEqual([r["max_wait"][0][-1], r["max_wait"][1][-1]],
                         [max(m.lane_max_wait[:2]), max(m.lane_max_wait[2:])])
        self.assertEqual(r["guard"][-1], m.guard_interventions)

    def test_window_and_q_values(self):
        agent = QLearningAgent()
        agent.q[(0, 0, 0, 0)] = [-1.234, -2.0]
        s = load_scenarios()["normal"].truncated(120)
        r = record_episode(LearnedController(agent, 5), s, 2000, seconds=30)
        self.assertEqual(r["seconds"], 30)
        self.assertEqual(len(r["q"]), 30)
        self.assertEqual(r["q"][0], [-1.23, -2.0])
        for bad in (0, 121):
            with self.assertRaises(ValueError):
                record_episode(FixedTimeAgent(16), s, 2000, seconds=bad)


    def test_first_seconds_of_a_recording_is_the_shorter_recording(self):
        def learned():  # a fresh agent each time: ties between equal Q-values use the agent's random generator
            agent = QLearningAgent()
            agent.q[(0, 0, 0, 0)] = [-1.234, -2.0]
            return LearnedController(agent, 5)

        s = load_scenarios()["rushhour_ns"].truncated(120)
        for controller in (lambda: FixedTimeAgent(16), learned):
            whole = record_episode(controller(), s, 2000)
            for seconds in (1, 45, 120):
                short = record_episode(controller(), s, 2000, seconds=seconds)
                cut = first_seconds(whole, seconds)
                self.assertEqual(cut, short)
                self.assertEqual(json.dumps(cut), json.dumps(short))  # same key order, too
        for bad in (0, 121):
            with self.assertRaises(ValueError):
                first_seconds(whole, bad)

if __name__ == "__main__":
    unittest.main()
