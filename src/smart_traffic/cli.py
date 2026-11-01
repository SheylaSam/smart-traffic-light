"""Reproduzierbare Läufe: simulieren, feste Pläne einstellen, Agenten trainieren und Steuerungen vergleichen."""
import argparse
from collections.abc import Callable
import json
from pathlib import Path
from statistics import fmean

from smart_traffic.agents.actuated import GapOutAgent
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.evaluation.artifacts import qtable_path, read_curve, read_manifest, read_plans
from smart_traffic.evaluation.compare import evaluate, pick_median_run, summarize, summary_markdown
from smart_traffic.evaluation.plots import plot_fairness, plot_learning_curves, plot_mean_wait
from smart_traffic.evaluation.seeds import TEST_SEEDS, TRAINING_RUN_SEEDS, VALIDATION_SEEDS
from smart_traffic.evaluation.tuning import DAY_WEIGHTS, tune_fixed_plan
from smart_traffic.replay.build import write_widgets
from smart_traffic.replay.chapters import REPLAY_SECONDS, ExportError, build_chapters
from smart_traffic.simulation.intersection import Intersection, SimulationConfig
from smart_traffic.simulation.scenarios import load_scenarios
from smart_traffic.training.loop import TrainingConfig, train

BASELINE = "tagesplan"


def _positive(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        raise argparse.ArgumentTypeError(f"muss eine ganze Zahl ab 1 sein, erhalten: {text}")
    return value


def _scenarios(args, seconds: int | None) -> dict:
    scenarios = load_scenarios()
    if seconds is None:
        return scenarios
    try:
        return {name: s.truncated(seconds) for name, s in scenarios.items()}
    except ValueError as error:
        args.parser.error(f"--episode-seconds: {error}")


def _seeds(args, seeds: tuple[int, ...]) -> tuple[int, ...]:
    return seeds[:args.max_seeds]


def _dump(path: Path, data, indent: int | None = None, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    separators = (",", ":") if compact else None
    path.write_text(json.dumps(data, indent=indent, separators=separators, ensure_ascii=False), encoding="utf-8")


def cmd_simulate(args) -> None:
    if args.steps < 1:
        args.parser.error("--steps muss positiv sein")
    env = Intersection(seed=args.seed)
    agent = FixedTimeAgent()
    for _ in range(args.steps):
        env.step(agent.act(env.observe()))
    print(json.dumps({"controller": "fixed_time", "steps": args.steps,
                      "seed": args.seed, "arrived": env.arrived,
                      "departed": env.departed, "remaining_queues": env.queues,
                      "total_wait_vehicle_seconds": env.total_wait,
                      "mean_departed_wait_seconds": env.snapshot()["mean_departed_wait"],
                      "max_wait_seconds": env.max_wait}, indent=2))


def cmd_tune(args) -> None:
    scenarios, seeds = _scenarios(args, args.episode_seconds), _seeds(args, VALIDATION_SEEDS)

    def tune(subset: dict, weights: dict[str, float]) -> dict:
        return tune_fixed_plan(subset, weights, seeds, coarse_step=args.coarse_step).as_dict()

    plans = {"weights": DAY_WEIGHTS, "seeds": list(seeds), "tagesplan": tune(scenarios, DAY_WEIGHTS),
             "best": {name: tune({name: s}, {name: 1.0}) for name, s in scenarios.items()}}
    _dump(Path(args.out), plans, indent=2)
    print(f"Pläne nach {args.out} geschrieben (Tagesplan: Nord–Süd {plans['tagesplan']['green_ns']} s, "
          f"Ost–West {plans['tagesplan']['green_ow']} s Grün)")


def _checkpoint_saver(folder: Path) -> Callable[[int, QLearningAgent], None]:
    return lambda done, agent: agent.save(folder / f"q_ep{done:04d}.json")


def cmd_train(args) -> None:
    if args.checkpoints is None:  # the defaults only as far as this training goes
        checkpoints = [k for k in TrainingConfig.checkpoints if k <= args.episodes]
    else:
        checkpoints = args.checkpoints
        outside = [k for k in checkpoints if not 0 <= k <= args.episodes]
        if outside:
            args.parser.error(f"--checkpoints: Werte müssen zwischen 0 und {args.episodes} (--episodes) liegen, "
                              f"ungültig: {', '.join(map(str, outside))}")
    scenarios = _scenarios(args, args.episode_seconds)
    config = TrainingConfig(episodes=args.episodes, checkpoints=tuple(sorted({*checkpoints, args.episodes})),
                            eval_seeds=_seeds(args, TrainingConfig.eval_seeds))
    runs, out = list(dict.fromkeys(args.runs)), Path(args.out)
    (out / "training.json").unlink(missing_ok=True)  # only a finished training may describe its runs
    for seed in runs:
        folder = out / f"run{seed}"
        folder.mkdir(parents=True, exist_ok=True)
        result = train(config, seed, scenarios, on_checkpoint=_checkpoint_saver(folder))
        _dump(folder / "curve.json", [[episode, wait] for episode, wait in result.curve])
        print(f"Lauf {seed}: {config.episodes} Episoden trainiert, Q-Tabellen in {folder}")
    _dump(out / "training.json", {
        "runs": runs, "episodes": config.episodes, "checkpoints": list(config.checkpoints),
        "episode_seconds": args.episode_seconds, "eval_scenario": config.eval_scenario,
        "eval_seeds": list(config.eval_seeds)}, indent=2)


def _read_models(args, models: Path) -> tuple[dict, dict, dict[int, Path], dict[int, list[tuple[int, float]]]]:
    """plans.json, training.json and the final Q-table and curve of exactly the runs it lists; leftovers in the
    folder are ignored."""
    try:
        plans, manifest = read_plans(models), read_manifest(models)
        runs = {seed: qtable_path(models, seed, manifest["episodes"]) for seed in manifest["runs"]}
        curves = {seed: read_curve(models, seed) for seed in manifest["runs"]}
    except FileNotFoundError as error:
        args.parser.error(str(error))
    return plans, manifest, runs, curves


def _fixed(plan: dict) -> FixedTimeAgent:
    return FixedTimeAgent(plan["green_ns"], plan["green_ow"])


def _learned(path: Path, sim: SimulationConfig) -> Callable[[str], LearnedController]:
    return lambda name: LearnedController(QLearningAgent.load(path), sim.min_green)


def cmd_evaluate(args) -> None:
    models, out = Path(args.models), Path(args.out)
    plans, manifest, runs, curves = _read_models(args, models)
    scenarios, seeds, sim = _scenarios(args, args.episode_seconds), _seeds(args, TEST_SEEDS), SimulationConfig()
    factories = {BASELINE: lambda name: _fixed(plans["tagesplan"]),
                 "bester_plan": lambda name: _fixed(plans["best"][name]),
                 "faustregel": lambda name: GapOutAgent(),
                 **{f"agent_run{seed}": _learned(path, sim) for seed, path in runs.items()}}
    rows = evaluate(factories, scenarios, seeds, sim)
    summary = summarize(rows, BASELINE)
    focus = TrainingConfig.eval_scenario
    demo_run = pick_median_run({seed: summary[focus][f"agent_run{seed}"]["improvement"] for seed in runs})
    curve_scenario = manifest["eval_scenario"]  # the curves' own setting, whatever this evaluation uses
    curve_rows = evaluate({BASELINE: factories[BASELINE]},
                          {curve_scenario: _scenarios(args, manifest["episode_seconds"])[curve_scenario]},
                          manifest["eval_seeds"], sim)
    curve_baseline = fmean(r["mean_wait"] for r in curve_rows)  # the Tagesplan line of the learning curve
    _dump(out / "rows.json", rows)
    _dump(out / "summary.json", {
        "baseline": BASELINE, "demo_run": demo_run, "seeds": list(seeds), "episode_seconds": args.episode_seconds,
        "curve_baseline": curve_baseline, "summary": summary,
        "runs": {seed: {name: table[f"agent_run{seed}"] for name, table in summary.items()}
                 for seed in runs}}, indent=2)
    print(f"{len(rows)} Episoden ausgewertet, Ergebnisse in {out}; Demo-Agent: Lauf {demo_run}")
    if args.figures:
        folder = Path(args.figures)
        folder.mkdir(parents=True, exist_ok=True)
        plot_learning_curves(curves, curve_baseline, folder / "lernkurve.png")
        labels = {name: scenario.label for name, scenario in scenarios.items()}
        plot_mean_wait(summary, folder / "wartezeit.png", labels=labels)
        plot_fairness(summary, folder / "fairness.png", labels=labels, max_wait=sim.max_wait)
        (folder / "summary.md").write_text(summary_markdown(summary, BASELINE, demo_run, seeds, labels=labels,
                                                            focus=focus), encoding="utf-8")
        print(f"Grafiken und summary.md in {folder}")


def cmd_export_replays(args) -> None:
    models, evaluation, out = Path(args.models), Path(args.evaluation), Path(args.out)
    try:
        chapters = build_chapters(models, evaluation, seconds=args.seconds)
    except ExportError as error:
        args.parser.error(str(error))
    for chapter in chapters:
        _dump(out / f"kapitel-{chapter['chapter']}.json", chapter, compact=True)  # embedded into widgets later
    print(f"{len(chapters)} Kapitel-Replays in {out} geschrieben")


def cmd_build_widget(args) -> None:
    try:
        paths = write_widgets(Path(args.replays), Path(args.out))
    except (FileNotFoundError, ValueError) as error:
        args.parser.error(str(error))
    print(f"{len(paths)} Widgets in {args.out} geschrieben: {', '.join(p.name for p in paths)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="smart-traffic", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True, metavar="befehl")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--episode-seconds", type=_positive, metavar="N",
                        help="alle Szenarien auf die ersten N Sekunden kürzen (für schnelle Probeläufe)")
    common.add_argument("--max-seeds", type=_positive, metavar="N",
                        help="nur die ersten N Seeds der jeweiligen Liste verwenden")

    def add(name: str, run: Callable, text: str, *, parents: tuple = ()) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text, description=text, parents=list(parents))
        sub.set_defaults(run=run, parser=sub)
        return sub

    sim = add("simulate", cmd_simulate, "Feste Ampel einmal simulieren und das Ergebnis als JSON ausgeben")
    sim.add_argument("--steps", type=int, default=300, help="Simulationssekunden (Standard: %(default)s)")
    sim.add_argument("--seed", type=int, default=42, help="Zufalls-Seed (Standard: %(default)s)")

    tune = add("tune", cmd_tune, "Feste Pläne auf den Validierungs-Seeds einstellen", parents=(common,))
    tune.add_argument("--out", default="models/plans.json", help="Zieldatei (Standard: %(default)s)")
    tune.add_argument("--coarse-step", type=_positive, default=5, metavar="N",
                      help="Rasterweite der Grobsuche in Sekunden (Standard: %(default)s)")

    fit = add("train", cmd_train, "Q-Learning-Agenten trainieren und Zwischenstände speichern", parents=(common,))
    fit.add_argument("--runs", type=_positive, nargs="+", default=list(TRAINING_RUN_SEEDS), metavar="SEED",
                     help="Seeds der Trainingsläufe (Standard: %(default)s)")
    fit.add_argument("--episodes", type=_positive, default=TrainingConfig.episodes,
                     help="Trainingsepisoden je Lauf (Standard: %(default)s)")
    fit.add_argument("--checkpoints", type=int, nargs="+", default=None, metavar="K",
                     help="Episodenzahlen, nach denen die Q-Tabelle gespeichert wird; 0 bis --episodes, "
                          "--episodes selbst kommt immer dazu (Standard: "
                          f"{' '.join(map(str, TrainingConfig.checkpoints))}, soweit nicht grösser als --episodes)")
    fit.add_argument("--out", default="models",
                     help="Zielordner, je Lauf ein Unterordner run<SEED> (Standard: %(default)s)")

    check = add("evaluate", cmd_evaluate, "Alle Steuerungen auf den Test-Seeds vergleichen", parents=(common,))
    check.add_argument("--models", default="models",
                       help="Ordner mit plans.json, training.json und run<SEED> (Standard: %(default)s)")
    check.add_argument("--out", default="outputs/evaluation", help="Zielordner für rows.json und summary.json "
                                                                   "(Standard: %(default)s)")
    check.add_argument("--figures", metavar="ORDNER",
                       help="zusätzlich Grafiken (PNG) und summary.md dorthin schreiben "
                            "(braucht pip install -e .[analysis])")

    export = add("export-replays", cmd_export_replays,
                 "Kapitel-Replays für die Präsentation aus Training und Auswertung exportieren")
    export.add_argument("--models", default="models",
                        help="Ordner mit plans.json, training.json und run<SEED> (Standard: %(default)s)")
    export.add_argument("--evaluation", default="outputs/evaluation",
                        help="Ordner mit rows.json und summary.json von `evaluate` (Standard: %(default)s)")
    export.add_argument("--out", default="outputs/replays",
                        help="Zielordner für kapitel-1.json bis kapitel-4.json (Standard: %(default)s)")
    export.add_argument("--seconds", type=_positive, default=REPLAY_SECONDS,
                        help="Sekunden je Replay, höchstens die Episodendauer (Standard: %(default)s)")

    widget = add("build-widget", cmd_build_widget,
                 "Aus den Kapitel-Replays eigenständige HTML-Widgets für Hazu bauen")
    widget.add_argument("--replays", default="outputs/replays",
                        help="Ordner mit kapitel-1.json bis kapitel-4.json von `export-replays` "
                             "(Standard: %(default)s)")
    widget.add_argument("--out", default="docs/widget",
                        help="Zielordner für kapitel-1.html bis kapitel-4.html (Standard: %(default)s)")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
