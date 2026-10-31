"""Compare controllers over many seeds: episode rows, paired summary statistics and a Markdown table."""
from collections.abc import Callable, Sequence
from statistics import fmean, median, stdev
from typing import Protocol

from smart_traffic.evaluation.runner import run_episode
from smart_traffic.simulation.intersection import Observation, SimulationConfig
from smart_traffic.simulation.scenarios import Scenario


class Controller(Protocol):
    def act(self, observation: Observation) -> int: ...


def evaluate(factories: dict[str, Callable[[str], Controller]], scenarios: dict[str, Scenario],
             seeds: Sequence[int], sim: SimulationConfig = SimulationConfig()) -> list[dict]:
    """One row per (controller, scenario, seed); every episode gets a fresh controller from its factory."""
    return [{"controller": controller, "scenario": name, "seed": seed,
             **run_episode(factory(name), scenario, seed, sim).as_dict()}
            for controller, factory in factories.items()
            for name, scenario in scenarios.items() for seed in seeds]


def _spread(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def summarize(rows: list[dict], baseline: str) -> dict:
    by_cell: dict[str, dict[str, dict[int, dict]]] = {}
    for r in rows:
        by_cell.setdefault(r["scenario"], {}).setdefault(r["controller"], {})[r["seed"]] = r
    summary = {}
    for scenario, controllers in by_cell.items():
        if baseline not in controllers:
            raise ValueError(f"Baseline {baseline} fehlt im Szenario {scenario}")
        base = {seed: r["mean_wait"] for seed, r in controllers[baseline].items()}
        summary[scenario] = {}
        for controller, by_seed in controllers.items():
            waits = {seed: r["mean_wait"] for seed, r in by_seed.items()}
            if controller == baseline:
                gains, wins = [0.0] * len(waits), []
            else:  # a baseline without any wait leaves nothing to improve
                gains = [1 - w / base[seed] if base[seed] else 0.0 for seed, w in waits.items()]
                wins = [w < base[seed] for seed, w in waits.items()]
            summary[scenario][controller] = {
                "mean_wait": fmean(waits.values()), "mean_wait_std": _spread(list(waits.values())),
                "improvement": fmean(gains), "improvement_std": _spread(gains),
                "win_rate": fmean(wins) if wins else 0.0,
                "max_lane_wait": max(max(r["lane_max_wait"]) for r in by_seed.values()),
                "guard_interventions": fmean(r["guard_interventions"] for r in by_seed.values())}
    return summary


def pick_median_run(values: dict[int, float]) -> int:
    """Key whose value is closest to the median; ties (up to float noise) go to the smallest key."""
    middle = median(values.values())
    return min(values, key=lambda key: (round(abs(values[key] - middle), 12), key))


def _de(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def summary_markdown(summary: dict, baseline: str, demo_run: int, seeds: Sequence[int]) -> str:
    demo = f"agent_run{demo_run}"
    lines = ["# Vergleich der Steuerungen", "",
             f"Test-Seeds {seeds[0]}–{seeds[-1]} ({len(seeds)} Seeds). Baseline ist `{baseline}`; "
             "Verbesserung und Gewinnquote sind je Seed gegen die Baseline gepaart, ± ist die Stichproben-Streuung "
             "über die Seeds. Je kleiner Wartezeit, längste Wartezeit und Schutz-Eingriffe, desto besser.", "",
             f"Demo-Agent: `{demo}` (Lauf mit der mittleren Verbesserung in `rushhour_ns`).", "",
             "| Szenario | Steuerung | Mittlere Wartezeit (s) | Verbesserung | Gewinnquote "
             "| Längste Wartezeit (s) | Schutz-Eingriffe (Ø) |", "|---|---|---|---|---|---|---|"]
    for scenario, controllers in summary.items():
        for controller, s in controllers.items():
            base = controller == baseline
            lines.append("| " + " | ".join([
                scenario, f"{controller} (Demo-Agent)" if controller == demo else controller,
                f"{_de(s['mean_wait'])} ± {_de(s['mean_wait_std'])}",
                "–" if base else f"{_de(100 * s['improvement'])} % ± {_de(100 * s['improvement_std'])}",
                "–" if base else f"{_de(100 * s['win_rate'], 0)} %",
                str(s["max_lane_wait"]), _de(s["guard_interventions"])]) + " |")
    return "\n".join(lines) + "\n"
