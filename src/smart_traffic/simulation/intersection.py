"""Discrete FIFO queues; each step represents one simulated second."""
from collections import deque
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


@dataclass
class Vehicle:
    identifier: int
    waited: int = 0


class Intersection:
    def __init__(self, config: SimulationConfig = SimulationConfig(), seed: int = 42):
        self.config = config
        self.rng = random.Random(seed)
        self.lanes = [deque() for _ in range(4)]
        self.green_axis = 0
        self.green_elapsed = 0
        self.clearance_remaining = 0
        self.departed = self.arrived = self.total_wait = self.elapsed = 0
        self.departed_wait = 0
        self.max_wait = 0
        self.lane_departed = [0] * 4
        self.lane_wait = [0] * 4
        self.last_departures = []
        self.last_phase = "green"
        self.last_axis = 0

    @property
    def queues(self) -> list[int]:
        return [len(lane) for lane in self.lanes]

    def observe(self) -> Observation:
        return Observation(tuple(self.queues), self.green_axis,
                           self.green_elapsed, self.clearance_remaining)

    def step(self, action: int) -> tuple[Observation, float]:
        if action not in (0, 1):
            raise ValueError("Action must be 0 (hold) or 1 (request switch)")
        self.last_departures = []
        for lane, probability in zip(self.lanes, self.config.arrival_rates):
            if self.rng.random() < probability:
                self.arrived += 1
                lane.append(Vehicle(self.arrived))

        if (action == 1 and self.clearance_remaining == 0
                and self.green_elapsed >= self.config.min_green):
            self.clearance_remaining = self.config.clearance

        self.last_axis = self.green_axis
        if self.clearance_remaining:
            self.last_phase = "clearance"
            self.clearance_remaining -= 1
            if self.clearance_remaining == 0:
                self.green_axis = 1 - self.green_axis
                self.green_elapsed = 0
        else:
            self.last_phase = "green"
            for i in ((0, 1) if self.green_axis == 0 else (2, 3)):
                if self.lanes[i]:
                    vehicle = self.lanes[i].popleft()
                    self.departed += 1
                    self.lane_departed[i] += 1
                    self.departed_wait += vehicle.waited
                    self.last_departures.append({"id": vehicle.identifier, "lane": i})
            self.green_elapsed += 1

        for i, lane in enumerate(self.lanes):
            self.lane_wait[i] += len(lane)
            for vehicle in lane:
                vehicle.waited += 1
                self.max_wait = max(self.max_wait, vehicle.waited)
        waiting = sum(self.queues)
        self.total_wait += waiting
        self.elapsed += 1
        return self.observe(), -float(waiting)

    def snapshot(self) -> dict:
        """Metrics include unfinished waits; departed mean is explicitly separate."""
        return {
            "elapsed": self.elapsed, "queues": self.queues,
            "vehicles": [[{"id": v.identifier, "wait": v.waited} for v in lane]
                         for lane in self.lanes],
            "green_axis": self.last_axis, "phase": self.last_phase,
            "green_elapsed": self.green_elapsed,
            "clearance_remaining": self.clearance_remaining,
            "arrived": self.arrived, "departed": self.departed,
            "total_wait": self.total_wait, "max_wait": self.max_wait,
            "mean_departed_wait": self.departed_wait / self.departed if self.departed else None,
            "lane_departed": self.lane_departed[:], "lane_wait": self.lane_wait[:],
            "departures": self.last_departures[:],
        }
