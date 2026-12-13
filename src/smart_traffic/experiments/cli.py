"""smart-traffic-exp2: train and evaluate the variants of Experiment 2 next to Lauf 1 (models/ stays untouched)."""
import argparse
import json
from pathlib import Path
from statistics import fmean

from smart_traffic.agents.actuated import GapOutAgent
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.evaluation.artifacts import read_curve, read_manifest, read_plans, qtable_path
from smart_traffic.evaluation.compare import evaluate, pick_median_run, summarize
from smart_traffic.evaluation.seeds import TEST_SEEDS, TRAINING_RUN_SEEDS
from smart_traffic.experiments.report import write_report
from smart_traffic.experiments.variants import VARIANTS, train_dqn, train_tabular
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import load_scenarios

BASELINE = "tagesplan"


def _dump(path: Path, data, indent: int | None = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=indent, ensure_ascii=False), encoding="utf-8")


def cmd_train(args) -> None:
    scenarios, root = load_scenarios(), Path(args.out)
    for name in args.variants:
        variant = VARIANTS[name]
        folder = root / name
        manifest_path = folder / "training.json"
        done = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"runs": []}
        for seed in args.runs:
            run_folder = folder / f"run{seed}"
            if variant.kind == "dqn":
                curve = train_dqn(variant, seed, scenarios, run_folder)
            else:
                curve = train_tabular(variant, seed, scenarios, run_folder)
            _dump(run_folder / "curve.json", [[e, w] for e, w in curve], indent=None)
            print(f"{variant.label}: Lauf {seed} fertig ({variant.episodes} Episoden)", flush=True)
            done["runs"] = sorted({*done["runs"], seed})
            _dump(manifest_path, {"variant": name, "label": variant.label, "kind": variant.kind,
                                  "episodes": variant.episodes, "runs": done["runs"]})


def cmd_evaluate(args) -> None:
    sim, scenarios, seeds = SimulationConfig(), load_scenarios(), TEST_SEEDS[:args.max_seeds]
    lauf1, exp = Path(args.lauf1), Path(args.models)
    plans, manifest1 = read_plans(lauf1), read_manifest(lauf1)
    factories = {BASELINE: lambda n: FixedTimeAgent(plans["tagesplan"]["green_ns"], plans["tagesplan"]["green_ow"]),
                 "bester_plan": lambda n: FixedTimeAgent(plans["best"][n]["green_ns"], plans["best"][n]["green_ow"]),
                 "faustregel": lambda n: GapOutAgent()}
    curves = {"L1": {s: read_curve(lauf1, s) for s in manifest1["runs"]}}
    for seed in manifest1["runs"]:
        path = qtable_path(lauf1, seed, manifest1["episodes"])
        factories[f"L1_run{seed}"] = lambda n, p=path: LearnedController(QLearningAgent.load(p), sim.min_green)
    variants = {"L1": {"label": "Lauf 1 · 500 Episoden (Referenz)", "episodes": manifest1["episodes"],
                       "runs": list(manifest1["runs"])}}
    for name in args.variants:
        manifest = json.loads((exp / name / "training.json").read_text())
        variant = VARIANTS[name]
        variants[name] = {"label": variant.label, "episodes": variant.episodes, "runs": manifest["runs"]}
        curves[name] = {}
        for seed in manifest["runs"]:
            path = exp / name / f"run{seed}" / f"q_ep{variant.episodes:04d}.json"
            factories[f"{name}_run{seed}"] = lambda n, p=path, v=variant: v.controller(p, sim)
            curves[name][seed] = [tuple(x) for x in json.loads((exp / name / f"run{seed}" / "curve.json").read_text())]
    print(f"Werte {len(factories)} Steuerungen auf {len(seeds)} Test-Seeds × {len(scenarios)} Szenarien aus …",
          flush=True)
    rows = evaluate(factories, scenarios, seeds, sim)
    summary = summarize(rows, BASELINE)
    for name, info in variants.items():
        info["demo_run"] = pick_median_run({s: summary["rushhour_ns"][f"{name}_run{s}"]["improvement"]
                                            for s in info["runs"]})
    out = Path(args.out)
    _dump(out / "rows.json", rows, indent=None)
    _dump(out / "summary.json", {"baseline": BASELINE, "seeds": list(seeds), "variants": variants,
                                 "summary": summary})
    curve_rows = evaluate({BASELINE: factories[BASELINE]}, {"rushhour_ns": scenarios["rushhour_ns"]},
                          manifest1["eval_seeds"], sim)
    baseline_wait = fmean(r["mean_wait"] for r in curve_rows)
    write_report(summary, variants, curves, seeds, Path(args.figures), max_wait=sim.max_wait,
                 baseline_wait=baseline_wait)
    print(f"{len(rows)} Episoden ausgewertet; Bericht und Grafiken in {args.figures}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="smart-traffic-exp2", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("train", help="Varianten trainieren")
    t.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=list(VARIANTS))
    t.add_argument("--runs", type=int, nargs="+", default=list(TRAINING_RUN_SEEDS))
    t.add_argument("--out", default="models_exp2")
    t.set_defaults(run=cmd_train)
    e = sub.add_parser("evaluate", help="Varianten gegen Lauf 1 und die Vergleichssteuerungen auswerten")
    e.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=list(VARIANTS))
    e.add_argument("--models", default="models_exp2")
    e.add_argument("--lauf1", default="models", help="Ordner von Lauf 1 (wird nur gelesen)")
    e.add_argument("--out", default="outputs/exp2")
    e.add_argument("--figures", default="docs/results_exp2")
    e.add_argument("--max-seeds", type=int, default=len(TEST_SEEDS))
    e.set_defaults(run=cmd_evaluate)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
