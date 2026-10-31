"""Gym-style episode wrapper: a scenario drives the arrival rates of one intersection."""
from smart_traffic.simulation.intersection import Intersection, Observation, SimulationConfig
from smart_traffic.simulation.scenarios import Scenario


class TrafficEnv:
    def __init__(self, scenario: Scenario, config: SimulationConfig = SimulationConfig()):
        self.scenario = scenario
        self.config = config
        self._intersection = None
        self._done = False

    @property
    def intersection(self) -> Intersection:
        if self._intersection is None:
            raise RuntimeError("Zuerst reset() aufrufen")
        return self._intersection

    def reset(self, seed: int) -> tuple[Observation, dict]:
        self._intersection = Intersection(self.config, seed)
        self._done = False
        return self._intersection.observe(), self._info()

    def step(self, action: int) -> tuple[Observation, float, bool, bool, dict]:
        intersection = self.intersection
        if self._done:
            raise RuntimeError("Die Episode ist beendet, zuerst reset() aufrufen")
        intersection.arrival_rates = list(self.scenario.rates_at(intersection.elapsed))
        observation, reward = intersection.step(action)
        self._done = intersection.elapsed >= self.scenario.duration
        return observation, reward, False, self._done, self._info()

    def _info(self) -> dict:
        return {"elapsed": self.intersection.elapsed,
                "guard_interventions": self.intersection.guard_interventions}
