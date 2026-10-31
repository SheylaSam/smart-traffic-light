"""Grid search for the best fixed plan: the day plan (weighted scenario mix) and one plan per scenario."""
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import product

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario

DAY_WEIGHTS = {"normal": 0.75, "rushhour_ns": 0.125, "rushhour_ow": 0.125}


@dataclass(frozen=True)
class FixedPlan:
    green_ns: int
    green_ow: int
    score: float

    def controller(self) -> FixedTimeAgent:
        return FixedTimeAgent(self.green_ns, self.green_ow)

    def as_dict(self) -> dict:
        return {"green_ns": self.green_ns, "green_ow": self.green_ow, "score": self.score}


def _validate(scenarios: dict[str, Scenario], weights: dict[str, float], seeds: Sequence[int]) -> None:
    unknown = sorted(set(weights) - set(scenarios))
    if unknown:
        raise ValueError(f"Gewichte für unbekannte Szenarien: {', '.join(unknown)}")
    if not seeds:
        raise ValueError("Zum Einstellen braucht es mindestens einen Seed")


def plan_score(green_ns: int, green_ow: int, scenarios: dict[str, Scenario], weights: dict[str, float],
               seeds: Sequence[int], sim: SimulationConfig = SimulationConfig()) -> float:
    _validate(scenarios, weights, seeds)
    agent = FixedTimeAgent(green_ns, green_ow)
    return sum(weight * sum(run_episode(agent, scenarios[name], seed, sim).mean_wait for seed in seeds) / len(seeds)
               for name, weight in weights.items())


def tune_fixed_plan(scenarios: dict[str, Scenario], weights: dict[str, float], seeds: Sequence[int],
                    sim: SimulationConfig = SimulationConfig(), coarse_step: int = 5,
                    refine_radius: int = 4) -> FixedPlan:
    _validate(scenarios, weights, seeds)
    if coarse_step < 1 or refine_radius < 0:
        raise ValueError("Rasterweite muss mindestens 1 und Verfeinerungsradius mindestens 0 sein")
    low, high = sim.min_green, sim.max_green
    scores: dict[tuple[int, int], float] = {}

    def best_of(pairs) -> tuple[int, int]:
        for pair in pairs:
            if pair not in scores:
                scores[pair] = plan_score(*pair, scenarios, weights, seeds, sim)
        return min(scores, key=lambda pair: (scores[pair], sum(pair), pair[0]))

    coarse = range(low, high + 1, coarse_step)
    green_ns, green_ow = best_of(product(coarse, coarse))

    def around(green: int) -> range:
        return range(max(low, green - refine_radius), min(high, green + refine_radius) + 1)

    green_ns, green_ow = best_of(product(around(green_ns), around(green_ow)))
    return FixedPlan(green_ns, green_ow, scores[(green_ns, green_ow)])
