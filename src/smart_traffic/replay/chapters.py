"""The four presentation chapters: pre-computed replays of the Tagesplan against the learned agent, plus the numbers
around them. Everything comes from what `tune`, `train` and `evaluate` left on disk; nothing is retrained."""
import json
from pathlib import Path
from statistics import fmean

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.evaluation.artifacts import qtable_path, read_curve, read_manifest, read_plans
from smart_traffic.evaluation.compare import pick_median_run
from smart_traffic.replay.record import first_seconds, record_episode
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

REPLAY_SECONDS = 900
BASELINE = "tagesplan"

CHAPTERS = (
    {"number": 1, "title": "Normaler Verkehr",
     "caption": "Gleichmässiger Verkehr aus allen Richtungen. Schon hier gibt die feste Ampel immer wieder Grün, "
                "obwohl drüben niemand kommt.",
     "scenario": "normal"},
    {"number": 2, "title": "Rushhour",
     "caption": "Nord–Süd ist voll. Achte auf „Grün für niemanden“: Die feste Ampel gibt der leeren Querstrasse "
                "oft Grün, die lernende viel seltener.",
     "scenario": "rushhour_ns"},
    {"number": 3, "title": "Die Ampel lernt",
     "caption": "Derselbe Rushhour-Verkehr – die lernende Ampel nach 0, 50 und 500 Trainingsepisoden.",
     "scenario": "rushhour_ns"},
    {"number": 4, "title": "Fairness & Ergebnis",
     "caption": "Wer zahlt den Preis? Längste Wartezeit je Richtung und das Ergebnis über alle Testläufe.",
     "scenario": "rushhour_ns"},
)

LABELS = {"tagesplan": "Feste Ampel (Tagesplan)", "bester_plan": "Bester fester Plan (je Szenario)",
          "faustregel": "Faustregel (verkehrsabhängig)", "agent": "Lernende Ampel"}

RESULT_FIELDS = ("mean_wait", "improvement", "wins", "n_seeds", "mean_wait_ns", "mean_wait_ow",
                 "max_wait_ns", "max_wait_ow", "guard_interventions")
SUMMARY_KEYS = ("demo_run", "summary", "runs", "seeds", "episode_seconds", "curve_baseline")
EVALUATE_AGAIN = "erneut `smart-traffic evaluate` ausführen"


class ExportError(ValueError):
    """The data on disk cannot be turned into chapters; the message says in German what to do."""


def _paired_improvements(rows: list[dict], scenario: str, agent_key: str, baseline: str) -> dict[int, float]:
    """Per seed `1 - agent / baseline` of the mean wait, like `summarize` (0.0 if the baseline never waited)."""
    waits: dict[int, dict[str, float]] = {}
    for row in rows:
        if row["scenario"] == scenario and row["controller"] in (agent_key, baseline):
            waits.setdefault(row["seed"], {})[row["controller"]] = row["mean_wait"]
    gains = {seed: 1 - w[agent_key] / w[baseline] if w[baseline] else 0.0
             for seed, w in waits.items() if agent_key in w and baseline in w}
    if not gains:
        raise ExportError(f"Keine Testläufe von {agent_key} und {baseline} im Szenario {scenario} gefunden; "
                          f"{EVALUATE_AGAIN}")
    return gains


def demo_seed(rows: list[dict], scenario: str, agent_key: str, baseline: str = BASELINE) -> int:
    """The test seed whose paired improvement over the baseline is closest to the median over all seeds."""
    return pick_median_run(_paired_improvements(rows, scenario, agent_key, baseline))


def _numeric(text: str) -> tuple[int, str]:
    return len(text), text  # "2" before "10" without parsing what might not be a number


def _read_evaluation(evaluation: Path, manifest: dict) -> tuple[list[dict], dict]:
    """rows.json and summary.json of an evaluation that belongs to exactly the runs in the manifest."""
    data = {}
    for name in ("summary.json", "rows.json"):
        path = evaluation / name
        if not path.is_file():
            raise ExportError(f"{path} fehlt; zuerst `smart-traffic evaluate` ausführen")
        data[name] = json.loads(path.read_text(encoding="utf-8"))
    rows, summary, path = data["rows.json"], data["summary.json"], evaluation / "summary.json"
    absent = [key for key in SUMMARY_KEYS if key not in summary]
    if absent:
        raise ExportError(f"{path} ist veraltet (es fehlt: {', '.join(absent)}); {EVALUATE_AGAIN}")
    trained = {str(run) for run in manifest["runs"]}
    if set(summary["runs"]) != trained:
        raise ExportError(f"{path} passt nicht zu training.json (ausgewertete Läufe: "
                          f"{', '.join(sorted(summary['runs'], key=_numeric))}; trainierte Läufe: "
                          f"{', '.join(sorted(trained, key=_numeric))}); {EVALUATE_AGAIN}")
    if str(summary["demo_run"]) not in trained:
        raise ExportError(f"{path}: Demo-Lauf {summary['demo_run']} gehört nicht zu training.json; {EVALUATE_AGAIN}")
    for scenario in {chapter["scenario"] for chapter in CHAPTERS}:
        table = summary["summary"].get(scenario, {})
        for controller in (BASELINE, "bester_plan", "faustregel", f"agent_run{summary['demo_run']}"):
            if controller not in table:
                raise ExportError(f"{path} enthält {controller} im Szenario {scenario} nicht; {EVALUATE_AGAIN}")
    return rows, summary


def _scenario_ref(scenario: Scenario) -> dict:
    return {"name": scenario.name, "label": scenario.label}


def _build(models: Path, evaluation: Path, seconds: int, sim: SimulationConfig) -> list[dict]:
    if seconds < 1:
        raise ExportError("Ein Replay dauert mindestens 1 Sekunde")
    manifest, plans = read_manifest(models), read_plans(models)
    rows, summary = _read_evaluation(evaluation, manifest)
    for run in manifest["runs"]:  # the whole training has to be there, not only what the replays load
        qtable_path(models, run, manifest["episodes"])
    curves = {run: dict(read_curve(models, run)) for run in manifest["runs"]}
    demo_run, seeds = summary["demo_run"], summary["seeds"]
    agent_key = f"agent_run{demo_run}"
    plan = plans["tagesplan"]
    scenarios = load_scenarios()
    try:
        if summary["episode_seconds"] is not None:
            scenarios = {name: s.truncated(summary["episode_seconds"]) for name, s in scenarios.items()}
    except ValueError as error:
        raise ExportError(f"{evaluation / 'summary.json'}: episode_seconds passt nicht zu den Szenarien ({error}); "
                          f"{EVALUATE_AGAIN}") from error

    def learned(episodes: int) -> LearnedController:  # a fresh agent for every replay
        return LearnedController(QLearningAgent.load(qtable_path(models, demo_run, episodes)), sim.min_green)

    evaluated = {(row["scenario"], row["seed"], row["controller"]): row for row in rows}
    chapters, improvements = [], {}
    for fixed in CHAPTERS:
        name = fixed["scenario"]
        scenario = scenarios[name]
        if name not in improvements:
            improvements[name] = _paired_improvements(rows, name, agent_key, BASELINE)
            if set(improvements[name]) != set(seeds):
                raise ExportError(f"rows.json und summary.json nennen verschiedene Test-Seeds im Szenario {name}; "
                                  f"{EVALUATE_AGAIN}")
        seed = pick_median_run(improvements[name])
        replay_seconds = min(seconds, scenario.duration)

        def record(controller) -> dict:
            return record_episode(controller, scenario, seed, sim, replay_seconds)

        def record_evaluated(controller, key: str) -> dict:
            """The replay of an episode that `evaluate` ran: the whole episode is played again and has to end as
            its row in rows.json does, otherwise the models changed since and the replay would show another run."""
            whole = record_episode(controller, scenario, seed, sim)
            row = evaluated[name, seed, key]
            again = whole["total_wait"][-1], whole["guard"][-1]
            saved = row.get("total_wait"), row.get("guard_interventions")
            if again != saved:
                raise ExportError(
                    f"Die Episode im Szenario {name}, Seed {seed}, Steuerung {key} passt nicht zu rows.json – "
                    f"{EVALUATE_AGAIN} (mit den Modellen in {models} jetzt {again[0]} Fzg·s Wartezeit und "
                    f"{again[1]} Schutz-Eingriffe, in {evaluation / 'rows.json'} {saved[0]} Fzg·s und {saved[1]})")
            return first_seconds(whole, replay_seconds)

        table = summary["summary"][name]
        chapter = {
            "chapter": fixed["number"], "title": fixed["title"], "caption": fixed["caption"],
            "scenario": _scenario_ref(scenario), "seed": seed, "n_seeds": len(seeds),
            "selection": f"Typischer Lauf: Seed {seed}, Verbesserung am nächsten am Median von {len(seeds)} "
                         "Testläufen",
            "seconds": replay_seconds,
            "rules": {"min_green": sim.min_green, "clearance": sim.clearance, "max_green": sim.max_green,
                      "max_wait": sim.max_wait, "startup_loss": sim.startup_loss},
            "hour": {"seconds": scenario.duration,  # the whole episode as evaluate ran it, after any truncation
                     "tagesplan": table[BASELINE]["mean_wait"], "agent": table[agent_key]["mean_wait"],
                     "improvement": table[agent_key]["improvement"], "wins": table[agent_key]["wins"],
                     "n_seeds": table[agent_key]["n_seeds"], "seed_improvement": improvements[name][seed]},
            "duel": [{"key": "tagesplan", "label": LABELS["tagesplan"],
                      "replay": record_evaluated(FixedTimeAgent(plan["green_ns"], plan["green_ow"]), BASELINE)},
                     {"key": "agent", "label": LABELS["agent"], "episodes": manifest["episodes"],
                      "replay": record_evaluated(learned(manifest["episodes"]), agent_key)}]}
        if fixed["number"] == 3:
            episodes = sorted(set.intersection(*(set(curve) for curve in curves.values())))
            chapter["checkpoints"] = [{"episodes": k, "replay": record(learned(k))}
                                      for k in sorted(manifest["checkpoints"])]
            chapter["curve"] = {
                "episodes": episodes,
                "mean": [fmean(curve[e] for curve in curves.values()) for e in episodes],
                "min": [min(curve[e] for curve in curves.values()) for e in episodes],
                "max": [max(curve[e] for curve in curves.values()) for e in episodes],
                "baseline": summary["curve_baseline"]}
        if fixed["number"] == 4:
            controllers = {"tagesplan": BASELINE, "bester_plan": "bester_plan", "faustregel": "faustregel",
                           "agent": agent_key}
            chapter["results"] = {
                "scenario": _scenario_ref(scenario),
                "rows": [{"key": key, "label": LABELS[key], **{f: table[controller][f] for f in RESULT_FIELDS}}
                         for key, controller in controllers.items()]}
        chapters.append(chapter)
    return chapters


def build_chapters(models: Path, evaluation: Path, seconds: int = REPLAY_SECONDS,
                   sim: SimulationConfig = SimulationConfig()) -> list[dict]:
    """The four chapter dicts, ready for json.dumps. Replays last `seconds` (at most the episode duration).
    Raises ExportError (a ValueError) if files are missing or the evaluation does not match the training: other
    runs, or duel episodes that no longer end as in rows.json (models tuned or trained again after `evaluate`)."""
    try:
        return _build(models, evaluation, seconds, sim)
    except FileNotFoundError as error:
        raise ExportError(str(error)) from error
