"""Simple actuated rule of thumb: switch once the green axis is empty and the red axis waits."""
from smart_traffic.simulation.intersection import Observation


class GapOutAgent:
    def act(self, observation: Observation) -> int:
        g = 2 * observation.green_axis
        green = observation.queues[g] + observation.queues[g + 1]
        return int(green == 0 and sum(observation.queues) > 0)
