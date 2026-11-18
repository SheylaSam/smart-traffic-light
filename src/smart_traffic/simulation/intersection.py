"""Discrete FIFO queues; each step represents one simulated second."""
from collections import deque
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class SimulationConfig:
    arrival_rates: tuple[float, float, float, float] = (0.25, 0.25, 0.25, 0.25)
    min_green: int = 5
    clearance: int = 3
    max_green: int = 60
    max_wait: int = 90
    startup_loss: int = 2

    def __post_init__(self):
        if len(self.arrival_rates) != 4 or any(not 0 <= p <= 1 for p in self.arrival_rates):
            raise ValueError("Expected four arrival probabilities in [0, 1]")
        if self.min_green < 1 or self.clearance < 1:
            raise ValueError("Phase durations must be positive")
        if self.max_green < self.min_green or self.max_wait < 1:
            raise ValueError("Max green must be at least min green and max wait positive")
        if not 0 <= self.startup_loss < self.min_green:
            raise ValueError("Startup loss must be in [0, min_green)")


@dataclass(frozen=True)
class Observation:
    queues: tuple[int, int, int, int]
    green_axis: int
    green_elapsed: int
    clearance_remaining: int
    # Experiment 2 (additive): wait of the front vehicle per approach; the Lauf-1 state encoding ignores it.
    oldest_wait: tuple[int, int, int, int] = (0, 0, 0, 0)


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
        self.arrival_rates = list(config.arrival_rates)
        # Interventions: every forced switch counts once; refused switch requests count at most once per green
        # phase, so the number does not depend on how often a controller repeats its request.
        self.guard_interventions = 0
        self._refusal_counted = False
        self.lane_max_wait = [0] * 4
        self.departed_waits = []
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
                           self.green_elapsed, self.clearance_remaining,
                           tuple(lane[0].waited if lane else 0 for lane in self.lanes))

    def count_waiting_longer_than(self, seconds: int) -> int:
        """Vehicles still waiting whose wait exceeds `seconds` (Experiment 2, fairness penalty)."""
        return sum(1 for lane in self.lanes for v in lane if v.waited > seconds)

    def step(self, action: int) -> tuple[Observation, float]:
        if action not in (0, 1):
            raise ValueError("Action must be 0 (hold) or 1 (request switch)")
        self.last_departures = []
        cfg = self.config
        for lane, probability in zip(self.lanes, self.arrival_rates):
            if self.rng.random() < probability:
                self.arrived += 1
                lane.append(Vehicle(self.arrived))

        if self.clearance_remaining == 0:
            green_lanes = [self.lanes[i] for i in ((0, 1) if self.green_axis == 0 else (2, 3))]
            red_lanes = [self.lanes[i] for i in ((2, 3) if self.green_axis == 0 else (0, 1))]
            oldest_red = max((lane[0].waited for lane in red_lanes if lane), default=0)
            oldest_green = max((lane[0].waited for lane in green_lanes if lane), default=0)
            max_green_due = self.green_elapsed >= cfg.max_green and any(red_lanes)
            guard_switch = oldest_red >= cfg.max_wait and oldest_red >= oldest_green
            guard_hold = oldest_green >= cfg.max_wait and oldest_green > oldest_red
            switch = (action == 1 or guard_switch or max_green_due) and not guard_hold
            if self.green_elapsed >= cfg.min_green:
                if guard_switch and action == 0 and not max_green_due:
                    self.guard_interventions += 1
                elif guard_hold and action == 1 and not self._refusal_counted:
                    self.guard_interventions += 1
                    self._refusal_counted = True
                if switch:
                    self.clearance_remaining = cfg.clearance

        self.last_axis = self.green_axis
        if self.clearance_remaining:
            self.last_phase = "clearance"
            self.clearance_remaining -= 1
            if self.clearance_remaining == 0:
                self.green_axis = 1 - self.green_axis
                self.green_elapsed = 0
                self._refusal_counted = False
        else:
            self.last_phase = "green"
            for i in ((0, 1) if self.green_axis == 0 else (2, 3)):
                if self.lanes[i] and self.green_elapsed >= cfg.startup_loss:
                    vehicle = self.lanes[i].popleft()
                    self.departed += 1
                    self.lane_departed[i] += 1
                    self.departed_wait += vehicle.waited
                    self.departed_waits.append(vehicle.waited)
                    self.lane_max_wait[i] = max(self.lane_max_wait[i], vehicle.waited)
                    self.last_departures.append({"id": vehicle.identifier, "lane": i})
            self.green_elapsed += 1

        for i, lane in enumerate(self.lanes):
            self.lane_wait[i] += len(lane)
            for vehicle in lane:
                vehicle.waited += 1
                self.max_wait = max(self.max_wait, vehicle.waited)
            if lane:
                self.lane_max_wait[i] = max(self.lane_max_wait[i], lane[0].waited)
        waiting = sum(self.queues)
        self.total_wait += waiting
        self.elapsed += 1
        return self.observe(), -float(waiting)

    def all_waits(self) -> list[int]:
        return self.departed_waits + [v.waited for lane in self.lanes for v in lane]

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
            "guard_interventions": self.guard_interventions,
            "lane_max_wait": self.lane_max_wait[:],
        }
