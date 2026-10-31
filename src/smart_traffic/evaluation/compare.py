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


# Directions: Nord/Süd are lanes 0 and 1, Ost/West lanes 2 and 3.
AXES = {"ns": (0, 1), "ow": (2, 3)}


def _spread(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def _axis_mean_wait(row: dict, lanes: tuple[int, int]) -> float:
    """Like mean_wait, restricted to one axis: summed waits of the vehicles that arrived there (still-waiting
    ones included) divided by their number; 0.0 if nobody arrived on that axis."""
    arrived = sum(row["lane_arrived"][i] for i in lanes)
    return sum(row["lane_total_wait"][i] for i in lanes) / arrived if arrived else 0.0


def summarize(rows: list[dict], baseline: str) -> dict:
    """Per scenario and controller: means over the seeds, paired gains against the baseline and, per direction,
    the mean wait (mean over seeds) and the longest wait (maximum over seeds and both approaches of the axis)."""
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
                "win_rate": fmean(wins) if wins else 0.0, "wins": sum(wins), "n_seeds": len(waits),
                "max_lane_wait": max(max(r["lane_max_wait"]) for r in by_seed.values()),
                **{f"mean_wait_{axis}": fmean(_axis_mean_wait(r, lanes) for r in by_seed.values())
                   for axis, lanes in AXES.items()},
                **{f"max_wait_{axis}": max(r["lane_max_wait"][i] for r in by_seed.values() for i in lanes)
                   for axis, lanes in AXES.items()},
                "guard_interventions": fmean(r["guard_interventions"] for r in by_seed.values())}
    return summary


def pick_median_run(values: dict[int, float]) -> int:
    """Key whose value is closest to the median; ties (up to float noise) go to the smallest key."""
    middle = median(values.values())
    return min(values, key=lambda key: (round(abs(values[key] - middle), 12), key))


def _de(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def summary_markdown(summary: dict, baseline: str, demo_run: int, seeds: Sequence[int],
                     labels: dict[str, str] | None = None, focus: str = "rushhour_ns") -> str:
    """German results table; labels maps scenario names to their display names (default: the names)."""
    labels = labels or {}
    demo = f"agent_run{demo_run}"
    lines = ["# Vergleich der Steuerungen", "",
             f"Test-Seeds {seeds[0]}–{seeds[-1]} ({len(seeds)} Seeds). Baseline ist `{baseline}`; "
             "Verbesserung und Gewinnquote sind je Seed gegen die Baseline gepaart (Gewinnquote: Anteil der Seeds "
             "mit tieferer mittlerer Wartezeit, in Klammern als Anzahl), ± ist die Stichproben-Standardabweichung "
             "über die Seeds. Je kleiner Wartezeit, längste Wartezeit und Schutz-Eingriffe, desto besser.", "",
             "Je Richtung (Nord/Süd = Zufahrten Nord und Süd, Ost/West = Ost und West): Ø Wartezeit ist die "
             "Wartezeit aller Fahrzeuge, die auf dieser Achse angekommen sind (noch wartende eingeschlossen), "
             "geteilt durch ihre Anzahl, gemittelt über die Seeds; längste Wartezeit ist das Maximum über alle "
             "Seeds und beide Zufahrten der Achse. Schutz-Eingriffe: jeder erzwungene Wechsel zählt einmal, "
             "abgelehnte Wechselwünsche zählen höchstens einmal je Grünphase; Mittel pro Episode (1 Stunde).", "",
             f"Demo-Agent: `{demo}` (Lauf, dessen Verbesserung in {labels.get(focus, focus)} dem Median der Läufe "
             "am nächsten liegt).", "",
             "| Szenario | Steuerung | Mittlere Wartezeit (s) | Verbesserung | Gewinnquote "
             "| Ø Wartezeit Nord/Süd (s) | Ø Wartezeit Ost/West (s) "
             "| Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) | Schutz-Eingriffe (Ø je Episode) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for scenario, controllers in summary.items():
        for controller, s in controllers.items():
            base = controller == baseline
            lines.append("| " + " | ".join([
                labels.get(scenario, scenario), f"{controller} (Demo-Agent)" if controller == demo else controller,
                f"{_de(s['mean_wait'])} ± {_de(s['mean_wait_std'])}",
                "–" if base else f"{_de(100 * s['improvement'])} % ± {_de(100 * s['improvement_std'])}",
                "–" if base else f"{_de(100 * s['win_rate'], 0)} % ({s['wins']} von {s['n_seeds']})",
                _de(s["mean_wait_ns"]), _de(s["mean_wait_ow"]), str(s["max_wait_ns"]), str(s["max_wait_ow"]),
                _de(s["guard_interventions"], 2)]) + " |")
    return "\n".join(lines) + "\n"
