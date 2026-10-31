"""Traffic scenarios: arrival probabilities per lane, piecewise constant over time."""
from dataclasses import dataclass, replace
import importlib.resources
import json
import random

Rates = tuple[float, float, float, float]


@dataclass(frozen=True)
class Scenario:
    name: str
    label: str
    duration: int
    phases: tuple[tuple[int, Rates], ...]  # (until second exclusive, rates)

    def __post_init__(self):
        if not self.phases:
            raise ValueError("Ein Szenario braucht mindestens eine Phase")
        previous = 0
        for until, rates in self.phases:
            if until <= previous:
                raise ValueError("Phasenenden müssen streng aufsteigen")
            if len(rates) != 4 or any(not 0 <= p <= 1 for p in rates):
                raise ValueError("Erwartet vier Ankunftswahrscheinlichkeiten in [0, 1]")
            previous = until
        if previous != self.duration:
            raise ValueError("Die letzte Phase muss mit der Dauer enden")

    def rates_at(self, t: int) -> Rates:
        for until, rates in self.phases:
            if t < until:
                return rates
        return self.phases[-1][1]

    def jittered(self, rng: random.Random, spread: float = 0.15) -> "Scenario":
        phases = tuple((until, tuple(min(1.0, max(0.0, p * rng.uniform(1 - spread, 1 + spread)))
                                     for p in rates)) for until, rates in self.phases)
        return replace(self, phases=phases)

    def truncated(self, duration: int) -> "Scenario":
        if not 0 < duration <= self.duration:
            raise ValueError(f"Kürzen geht nur auf 1 bis {self.duration} Sekunden")
        starts = (0,) + tuple(until for until, _ in self.phases[:-1])
        phases = tuple((min(until, duration), rates)
                       for start, (until, rates) in zip(starts, self.phases) if start < duration)
        return replace(self, duration=duration, phases=phases)

    @classmethod
    def from_dict(cls, data: dict) -> "Scenario":
        phases = tuple((p["until"], tuple(p["rates"])) for p in data["phases"])
        return cls(data["name"], data["label"], data["duration"], phases)


def load_scenarios() -> dict[str, Scenario]:
    folder = importlib.resources.files("smart_traffic") / "scenarios"
    files = sorted((f for f in folder.iterdir() if f.name.endswith(".json")), key=lambda f: f.name)
    scenarios = (Scenario.from_dict(json.loads(f.read_text(encoding="utf-8"))) for f in files)
    return {s.name: s for s in scenarios}
