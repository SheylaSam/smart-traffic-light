"""Discrete queue model. Arrival randomness is independent of the controller."""
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class SimulationConfig:
    arrival_rates: tuple[float, float, float, float] = (0.25, 0.25, 0.25, 0.25)
    min_green: int = 5
    clearance: int = 3

    def __post_init__(self):
        if len(self.arrival_rates) != 4 or any(not 0 <= p <= 1 for p in self.arrival_rates):
            raise ValueError("Expected four arrival probabilities in [0, 1]")
        if self.min_green < 1 or self.clearance < 1:
            raise ValueError("Phase durations must be positive")


@dataclass(frozen=True)
class Observation:
    queues: tuple[int, int, int, int]
    green_axis: int
    green_elapsed: int
    clearance_remaining: int


class Intersection:
    def __init__(self, config: SimulationConfig = SimulationConfig(), seed: int = 42):
        self.config = config
        self.rng = random.Random(seed)
        self.queues = [0, 0, 0, 0]
        self.green_axis = 0
        self.green_elapsed = 0
        self.clearance_remaining = 0
        self.departed = 0
        self.arrived = 0
        self.total_wait = 0

    def observe(self) -> Observation:
        return Observation(tuple(self.queues), self.green_axis,
                           self.green_elapsed, self.clearance_remaining)

    def step(self, action: int) -> tuple[Observation, float]:
        if action not in (0, 1):
            raise ValueError("Action must be 0 (hold) or 1 (request switch)")
        for i, probability in enumerate(self.config.arrival_rates):
            arrivals = int(self.rng.random() < probability)
            self.queues[i] += arrivals
            self.arrived += arrivals

        if (action == 1 and self.clearance_remaining == 0
                and self.green_elapsed >= self.config.min_green):
            self.clearance_remaining = self.config.clearance

        if self.clearance_remaining:
            self.clearance_remaining -= 1
            if self.clearance_remaining == 0:
                self.green_axis = 1 - self.green_axis
                self.green_elapsed = 0
        else:
            lanes = (0, 1) if self.green_axis == 0 else (2, 3)
            for i in lanes:
                if self.queues[i]:
                    self.queues[i] -= 1
                    self.departed += 1
            self.green_elapsed += 1

        waiting = sum(self.queues)
        self.total_wait += waiting
        return self.observe(), -float(waiting)
