"""Fixed green duration per axis; the environment enforces clearance intervals."""
from smart_traffic.simulation.intersection import Observation


class FixedTimeAgent:
    def __init__(self, green_ns: int = 15, green_ow: int | None = None):
        if green_ow is None:
            green_ow = green_ns
        if green_ns < 1 or green_ow < 1:
            raise ValueError("Green duration must be positive")
        self.green_ns, self.green_ow = green_ns, green_ow

    def act(self, observation: Observation) -> int:
        green = self.green_ow if observation.green_axis else self.green_ns
        return int(observation.clearance_remaining == 0 and observation.green_elapsed >= green)
