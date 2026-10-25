"""Fixed green duration; the environment enforces clearance intervals."""
from smart_traffic.simulation.intersection import Observation


class FixedTimeAgent:
    def __init__(self, green_seconds: int = 15):
        if green_seconds < 1:
            raise ValueError("Green duration must be positive")
        self.green_seconds = green_seconds

    def act(self, observation: Observation) -> int:
        return int(observation.clearance_remaining == 0
                   and observation.green_elapsed >= self.green_seconds)
