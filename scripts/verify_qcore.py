"""Prüft, dass die JavaScript-Simulation in q-core.html dasselbe rechnet wie Python.

Python spielt Seed 2018 (rushhour_ns) und normal (2030) mit dem Demo-Agenten (500 Ep., Lauf aus docs/results/summary.md), Faustregel und Tagesplan.
Node bekommt dieselben Ankünfte und muss Sekunde für Sekunde dieselben Aktionen, Warteschlangen,
Wartezeiten und Schutz-Eingriffe liefern. Bei Gleichstand der Q-Werte übernimmt JS die Python-Wahl.
"""
import json
import random
import subprocess
import sys
from pathlib import Path

from smart_traffic.agents.actuated import GapOutAgent
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.scenarios import Scenario, load_scenarios

from build_qcore import demo_run  # scripts/ liegt beim Aufruf als `python scripts/verify_qcore.py` im Suchpfad

ROOT = Path(__file__).resolve().parent.parent
SECONDS = 3600


def trace(scenario, seed, kind):
    env = TrafficEnv(scenario)
    obs, _ = env.reset(seed)
    shadow = random.Random(seed)
    if kind == "agent":
        ctrl = LearnedController(QLearningAgent.load(ROOT / f"models/run{demo_run()}/q_ep0500.json"), min_green=5)
    elif kind == "faust":
        ctrl = GapOutAgent()
    elif kind == "tages":
        ctrl = FixedTimeAgent(15, 15)
    else:  # Extremfälle, die Maximalgrün und Wartezeit-Schutz auslösen
        ctrl = type("Const", (), {"act": staticmethod(lambda o, a=int(kind == "switch"): a)})()
    steps = []
    for _ in range(SECONDS):
        rates = scenario.rates_at(env.intersection.elapsed)
        arrivals = [shadow.random() < p for p in rates]
        tie = kind == "agent" and len(set(ctrl.q_values(obs))) == 1
        action = ctrl.act(obs)
        obs, _, _, done, info = env.step(action)
        x = env.intersection
        steps.append({"arr": arrivals, "a": action, "tie": tie, "q": list(x.queues),
                      "tw": x.total_wait, "g": x.guard_interventions, "ax": x.green_axis})
        if done:
            break
    return steps


def main():
    scenarios = load_scenarios()
    cases = [{"name": f"{s}/{seed}/{k}", "kind": k, "steps": trace(scenarios[s], seed, k)}
             for s, seed in (("rushhour_ns", 2018), ("normal", 2030), ("rushhour_ow", 2005))
             for k in ("agent", "faust", "tages")]
    overload = Scenario("overload", "Überlast", SECONDS, ((SECONDS, (0.45, 0.45, 0.4, 0.4)),))
    cases += [{"name": f"overload/7/{k}", "kind": k, "steps": trace(overload, 7, k)}
              for k in ("agent", "hold", "switch")]
    path = ROOT / "outputs" / "qcore_trace.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(cases), encoding="utf-8")
    result = subprocess.run(["node", str(ROOT / "scripts" / "verify_qcore.mjs"), str(path),
                             str(ROOT / "docs" / "widget" / "q-core.html")])
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
