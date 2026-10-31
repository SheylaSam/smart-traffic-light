import json
from threading import Thread
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from smart_traffic.simulation.intersection import Intersection, SimulationConfig
from smart_traffic.visualization.server import TrafficServer


class WaitTests(unittest.TestCase):
    def test_individual_waits_sum_to_aggregate_including_unfinished(self):
        env = Intersection(seed=8)
        for _ in range(120):
            env.step(int(env.green_elapsed >= 8))
            unfinished = sum(v.waited for lane in env.lanes for v in lane)
            self.assertEqual(env.total_wait, env.departed_wait + unfinished)
            self.assertEqual(sum(env.lane_wait), env.total_wait)
            self.assertEqual(sum(env.lane_departed), env.departed)

    def test_known_red_wait_and_departure(self):
        env = Intersection(SimulationConfig((0, 0, 1, 0), min_green=2, clearance=2, startup_loss=0))
        env.step(0)
        env.step(0)
        env.step(1)
        env.step(0)
        self.assertEqual(env.max_wait, 4)
        self.assertIsNone(env.snapshot()['mean_departed_wait'])
        env.step(0)
        self.assertEqual(env.snapshot()['mean_departed_wait'], 4)
        self.assertEqual(env.queues[2], 4)


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = TrafficServer(('127.0.0.1', 0))
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def post(self, path, data):
        request = Request(self.url + path, json.dumps(data).encode(),
                          {'Content-Type': 'application/json'})
        with urlopen(request) as response:
            return json.load(response)

    def test_static_assets(self):
        for path in ('/', '/app.js', '/style.css'):
            with urlopen(self.url + path) as response:
                self.assertEqual(response.status, 200)
                self.assertGreater(len(response.read()), 100)

    def test_reset_replays_arrivals_and_separates_sessions(self):
        one = self.post('/api/reset', {'seed': 11})
        two = self.post('/api/reset', {'seed': 11})
        for _ in range(30):
            a = self.post('/api/step', {'session': one['session']})
        b = self.post('/api/step', {'session': two['session']})
        self.assertEqual(b['elapsed'], 1)
        replay = self.post('/api/reset', {'session': one['session'], 'seed': 11})
        for _ in range(30):
            replay = self.post('/api/step', {'session': replay['session']})
        self.assertEqual(a, replay)

    def test_invalid_parameters(self):
        for options in ({'rates': [-1, 0, 0, 0]}, {'green': 1}, {'seed': 'x'}):
            with self.assertRaises(HTTPError) as failure:
                self.post('/api/reset', options)
            self.assertEqual(failure.exception.code, 400)
            failure.exception.close()
