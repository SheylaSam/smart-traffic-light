# Kern: Regeln, Training, Auswertung – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Die Simulation bekommt die festen Regeln aus dem Design, ein trainierter Q-Learning-Agent und die festen Vergleichspläne werden reproduzierbar über Testläufe verglichen, und die Ergebnisse liegen als Zahlen und Grafiken vor (Prüfpunkt Woche 2).

**Architecture:** `Intersection` bleibt die sekundengenaue Mechanik und erhält Anfahrverlust, Maximalgrün und Wartezeit-Schutz. Darüber liegt `TrafficEnv` mit `reset`/`step` nach Gym-Muster und zeitabhängigen Szenarien. Agenten, Trainingsschleife, Rastersuche und Auswertung sind getrennte Module. Die CLI verbindet sie zu `tune` → `train` → `evaluate`.

**Tech Stack:** Python ≥ 3.10, Standardbibliothek, `unittest`; matplotlib nur als optionales Extra `analysis`.

**Spec:** [docs/superpowers/specs/2026-10-31-lernende-ampel-design.md](../specs/2026-10-31-lernende-ampel-design.md)

**Zusammenarbeit (Spec §5):** Vor dem Start wird jeder Task als GitHub Issue mit Verweis auf diesen Plan angelegt und auf ein Projekt-Board gesetzt; Tasks ohne offene Abhängigkeit bekommen das Label `guter Einstieg`. Gearbeitet wird auf einem Branch mit Pull Request.

**Folgepläne (nach dem Prüfpunkt):** Plan 2 „Replay-Export & Widget“ (Spec 6.7, 6.8), Plan 3 „Präsentation“ (Spec 4). Sie bauen auf den Schnittstellen dieses Plans auf und werden erst geschrieben, wenn die Ergebnisse aus Task 9 vorliegen.

## Global Constraints

- Python ≥ 3.10. Laufzeit ohne externe Bibliotheken; matplotlib nur über `pip install -e .[analysis]` und nur in `evaluation/plots.py` importiert.
- Tests mit `unittest`: `python -m unittest discover -s tests -v`. Bestehende Tests bleiben grün.
- Zufahrten in der Reihenfolge Nord, Süd, Ost, West = Index 0–3; Achse 0 = Nord/Süd, Achse 1 = Ost/West.
- Feste Regeln (Standardwerte in `SimulationConfig`): `min_green=5`, `clearance=3`, `max_green=60`, `max_wait=90`, `startup_loss=2`.
- Szenarien, Dauer 3600 s: `normal` = (0.13, 0.13, 0.13, 0.13); `rushhour_ns` = (0.33, 0.33, 0.09, 0.09); `rushhour_ow` = (0.09, 0.09, 0.33, 0.33).
- Tagesgewichte: `normal` 0.75, `rushhour_ns` 0.125, `rushhour_ow` 0.125. Raster und Gewichte werden vor der ersten Auswertung fixiert und danach nicht verändert.
- Seeds: Validierung 1000–1019, Test 2000–2049, Trainingsläufe 1–5, Episoden-Seeds aus [1 000 000, 2 000 000). Testseeds werden nie zum Einstellen verwendet.
- Q-Learning: α = 0.1, γ = 0.98, ε linear 1.0 → 0.05 über alle Episoden, 500 Episoden, Zwischenstände nach 0, 50, 500 Episoden. Belohnung: minus wartende Fahrzeuge nach dem Schritt.
- Ankünfte hängen nur von Szenario, Jitter und Seed ab: genau vier Zufallszahlen pro Sekunde aus dem Ankunftsgenerator, unabhängig von Aktionen und Regeln.
- Bezeichner im Code englisch (wie bestehender Code), Texte für Menschen (CLI-Fehler, Doku, Grafiken) deutsch. Commit-Messages englisch wie bisher.

## Review Focus

1. Gleiche Seeds müssen für alle Steuerungen identische Ankünfte liefern, auch mit Szenario-Phasen, Jitter, Maximalgrün und Wartezeit-Schutz. Sonst ist jeder Vergleich wertlos. → Task 2, `test_arrivals_identical_across_controllers_with_phases`.
2. Mittlere Wartezeit und 95-%-Wert müssen Fahrzeuge einschliessen, die am Ende noch warten. Sonst steht eine Steuerung besser da, die eine Richtung aushungert. → Task 5, `test_waiting_vehicles_count_at_horizon`.
3. Das Episodenende ist ein Zeitlimit, kein Endzustand: Das Update im letzten Schritt muss weiter bootstrappen. → Task 6, `test_truncation_is_not_terminal`.
4. Eine geladene Q-Tabelle muss dieselben Entscheidungen treffen wie die gespeicherte und für unbekannte Zustände [0, 0] liefern. → Task 3, `test_roundtrip_preserves_decisions_and_unknown_states`.
5. Validierungs-, Test- und Trainingsseeds dürfen sich nie überschneiden, und `tune` darf nur Validierungsseeds benutzen. → Task 8, `test_seed_sets_disjoint` und `test_cli_pipeline_end_to_end`.

---

### Task 1: Feste Regeln in der Kreuzung

**Files:**
- Modify: `src/smart_traffic/simulation/intersection.py`
- Modify: `tests/test_core.py`, `tests/test_visualization.py` (bestehende Tests mit `startup_loss=0`)
- Create: `tests/test_rules.py`

**Interfaces:**
- Produces:
  - `SimulationConfig(arrival_rates=(0.25,)*4, min_green=5, clearance=3, max_green=60, max_wait=90, startup_loss=2)`; `ValueError` wenn `max_green < min_green`, `max_wait < 1` oder nicht `0 <= startup_loss < min_green`.
  - `Intersection.arrival_rates: list[float]` – pro Schritt veränderbar, Startwert `config.arrival_rates`.
  - `Intersection.guard_interventions: int`, `Intersection.lane_max_wait: list[int]` (längste Wartezeit je Zufahrt inkl. noch Wartender), `Intersection.departed_waits: list[int]`, `Intersection.all_waits() -> list[int]` (abgefahrene + noch wartende).
  - `snapshot()` enthält zusätzlich `"guard_interventions"` und `"lane_max_wait"`.
  - `step(action) -> tuple[Observation, float]` bleibt unverändert in der Signatur.

- [ ] **Step 1: Bestehende Tests auf `startup_loss=0` umstellen**

In `tests/test_core.py`: `test_switch_respects_minimum_green_and_clearance` nutzt `SimulationConfig((0, 0, 0, 0), min_green=2, clearance=2, startup_loss=0)`; `test_reward_matches_waiting` nutzt `SimulationConfig((1, 1, 1, 1), startup_loss=0)`. In `tests/test_visualization.py`: `test_known_red_wait_and_departure` nutzt `SimulationConfig((0, 0, 1, 0), min_green=2, clearance=2, startup_loss=0)`.

- [ ] **Step 2: Neue Regeltests schreiben**

```python
# tests/test_rules.py
class RuleTests(unittest.TestCase):
    def test_config_rejects_invalid_rules(self):
        for kwargs in ({"max_green": 4}, {"max_wait": 0}, {"startup_loss": 5}, {"startup_loss": -1}):
            with self.assertRaises(ValueError):
                SimulationConfig(**kwargs)

    def test_startup_loss_delays_first_departure(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), startup_loss=2))
        env.lanes[0].append(Vehicle(1))
        env.step(0); env.step(0)
        self.assertEqual(env.queues[0], 1)
        env.step(0)
        self.assertEqual(env.queues[0], 0)

    def test_max_green_switches_only_when_cross_traffic_waits(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_green=8, startup_loss=0))
        for _ in range(20):
            env.step(0)
        self.assertEqual((env.green_axis, env.clearance_remaining), (0, 0))
        env.lanes[2].append(Vehicle(1))
        env.step(0)
        self.assertGreater(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 0)

    def test_wait_guard_forces_switch_and_counts(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_wait=10, startup_loss=0))
        env.lanes[2].append(Vehicle(1, waited=10))
        env.green_elapsed = 5
        env.step(0)
        self.assertGreater(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 1)

    def test_wait_guard_blocks_switch_away_from_long_waiter(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0), max_wait=10, startup_loss=4))
        env.lanes[0].extend([Vehicle(1, waited=12), Vehicle(2, waited=12)])
        env.lanes[2].append(Vehicle(3, waited=3))
        env.green_elapsed = 0
        for _ in range(5):
            env.step(0)
        env.step(1)
        self.assertEqual(env.clearance_remaining, 0)
        self.assertEqual(env.guard_interventions, 1)

    def test_wait_guard_bounds_adversarial_controller(self):
        favor_major = lambda e: 0 if e.green_axis == 0 else int(e.green_elapsed >= 5)
        for seed in (0, 1, 2):
            env = Intersection(SimulationConfig((0.33, 0.33, 0.09, 0.09)), seed)
            for _ in range(3600):
                env.step(favor_major(env))
            self.assertLessEqual(max(env.lane_max_wait), 105)
            self.assertGreater(env.guard_interventions, 0)

    def test_reasonable_plan_never_triggers_guard(self):
        env = Intersection(SimulationConfig((0.33, 0.33, 0.09, 0.09)), 3)
        for _ in range(3600):
            env.step(int(env.green_elapsed >= 16))
        self.assertEqual(env.guard_interventions, 0)

    def test_arrival_rates_can_change_per_step(self):
        env = Intersection(SimulationConfig((0, 0, 0, 0)))
        env.arrival_rates = [0, 0, 1, 0]
        env.step(0)
        self.assertEqual(env.queues, [0, 0, 1, 0])

    def test_all_waits_includes_waiting_vehicles(self):
        env = Intersection(SimulationConfig((0, 0, 1, 0), startup_loss=0))
        for _ in range(3):
            env.step(0)
        self.assertEqual(sorted(env.all_waits()), [1, 2, 3])
        self.assertEqual(env.lane_max_wait, [0, 0, 3, 0])
```

- [ ] **Step 3: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_rules -v`
Expected: FAIL (`TypeError: unexpected keyword argument 'max_green'` o. ä.)

- [ ] **Step 4: Regeln in `Intersection.step` implementieren**

Ablauf pro Schritt bleibt: Ankünfte (genau vier Zufallszahlen, Raten aus `self.arrival_rates`) → Schaltentscheidung → Räumung oder Abfahrten → Wartezeiten erhöhen. Abfahrten nur, wenn `green_elapsed >= startup_loss`; abgefahrene Wartezeiten in `departed_waits`. `lane_max_wait[i]` nach dem Erhöhen aus dem vordersten Fahrzeug der Zufahrt (FIFO, es wartet am längsten). Die Schaltentscheidung, nur wenn `clearance_remaining == 0`:

```python
oldest_red = max((lane[0].waited for lane in red_lanes if lane), default=0)
oldest_green = max((lane[0].waited for lane in green_lanes if lane), default=0)
max_green_due = self.green_elapsed >= cfg.max_green and any(red_lanes)
guard_switch = oldest_red >= cfg.max_wait and oldest_red >= oldest_green
guard_hold = oldest_green >= cfg.max_wait and oldest_green > oldest_red
switch = (action == 1 or guard_switch or max_green_due) and not guard_hold
if self.green_elapsed >= cfg.min_green:
    if (guard_switch and action == 0 and not max_green_due) or (guard_hold and action == 1):
        self.guard_interventions += 1
    if switch:
        self.clearance_remaining = cfg.clearance
```

- [ ] **Step 5: Alle Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS (inkl. `test_core`, `test_visualization`)

- [ ] **Step 6: Commit**

```bash
git add src/smart_traffic/simulation/intersection.py tests/
git commit -m "Add startup loss, max green and wait guard rules"
```

### Task 2: Szenarien und Episoden-Umgebung

**Files:**
- Create: `src/smart_traffic/simulation/scenarios.py`, `src/smart_traffic/simulation/env.py`
- Create: `src/smart_traffic/scenarios/normal.json`, `rushhour_ns.json`, `rushhour_ow.json`
- Modify: `pyproject.toml` (`[tool.setuptools.package-data]` ergänzen: `"smart_traffic" = ["scenarios/*.json"]`)
- Create: `tests/test_env.py`

**Interfaces:**
- Consumes: `SimulationConfig`, `Intersection.arrival_rates`, `Intersection.guard_interventions` (Task 1)
- Produces:
  - `Scenario(name: str, label: str, duration: int, phases: tuple[tuple[int, tuple[float, float, float, float]], ...])` (frozen dataclass). `phases` = (bis-Sekunde exklusiv, Raten); `until` streng steigend, letztes `until == duration`, Raten ∈ [0, 1], sonst `ValueError`.
  - `Scenario.rates_at(t: int) -> tuple[float, float, float, float]`
  - `Scenario.jittered(rng: random.Random, spread: float = 0.15) -> Scenario` – jede Rate × `rng.uniform(1 - spread, 1 + spread)`, auf [0, 1] begrenzt.
  - `Scenario.truncated(duration: int) -> Scenario` – kürzt auf `duration` Sekunden (für schnelle Tests und CI).
  - `Scenario.from_dict(data: dict) -> Scenario`; `load_scenarios() -> dict[str, Scenario]` (aus `smart_traffic/scenarios/*.json`, Schlüssel = `name`).
  - JSON-Format: `{"name": "...", "label": "...", "duration": 3600, "phases": [{"until": 3600, "rates": [..4..]}]}`; Labels: „Normaler Verkehr“, „Rushhour Nord–Süd“, „Rushhour Ost–West“.
  - `TrafficEnv(scenario: Scenario, config: SimulationConfig = SimulationConfig())` mit `reset(seed: int) -> tuple[Observation, dict]`, `step(action: int) -> tuple[Observation, float, bool, bool, dict]` (`terminated` immer `False`, `truncated` wenn `elapsed == duration`), Property `intersection`. `info = {"elapsed": int, "guard_interventions": int}`. `step` vor `reset` oder nach Ende → `RuntimeError`.
  - Ein Controller ist jedes Objekt mit `act(observation: Observation) -> int`.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_env.py
PHASED = Scenario("t", "Test", 10, ((5, (0, 0, 1, 0)), (10, (0, 0, 0, 1))))

class ScenarioTests(unittest.TestCase):
    def test_builtin_scenarios(self):
        s = load_scenarios()
        self.assertEqual(set(s), {"normal", "rushhour_ns", "rushhour_ow"})
        self.assertEqual(s["rushhour_ns"].rates_at(0), (0.33, 0.33, 0.09, 0.09))
        self.assertEqual(s["normal"].duration, 3600)

    def test_invalid_scenarios_rejected(self):
        for phases in ((), ((5, (0, 0, 0, 0)),), ((10, (2, 0, 0, 0)),), ((6, (0,) * 4), (6, (0,) * 4))):
            with self.assertRaises(ValueError):
                Scenario("x", "x", 10, phases)

    def test_jitter_stays_within_spread(self):
        base = load_scenarios()["rushhour_ns"]
        j = base.jittered(random.Random(1), 0.15)
        for a, b in zip(base.rates_at(0), j.rates_at(0)):
            self.assertLessEqual(abs(b - a), 0.15 * a + 1e-12)

    def test_truncated(self):
        self.assertEqual(PHASED.truncated(7).phases, ((5, (0, 0, 1, 0)), (7, (0, 0, 0, 1))))

class EnvTests(unittest.TestCase):
    def test_rates_follow_phases_and_truncate(self):
        env = TrafficEnv(PHASED, SimulationConfig((0, 0, 0, 0)))
        env.reset(0)
        for t in range(10):
            _, _, terminated, truncated, _ = env.step(0)
            self.assertFalse(terminated)
            self.assertEqual(truncated, t == 9)
        self.assertEqual(env.intersection.queues, [0, 0, 5, 5])
        with self.assertRaises(RuntimeError):
            env.step(0)

    def test_arrivals_identical_across_controllers_with_phases(self):
        scenario = load_scenarios()["rushhour_ns"].jittered(random.Random(4)).truncated(600)
        hold, switch, fixed = (TrafficEnv(scenario) for _ in range(3))
        for e in (hold, switch, fixed):
            e.reset(1000)
        agent = FixedTimeAgent(16)
        for _ in range(600):
            hold.step(0); switch.step(1)
            fixed.step(agent.act(fixed.intersection.observe()))
            self.assertEqual(hold.intersection.arrived, switch.intersection.arrived)
            self.assertEqual(hold.intersection.arrived, fixed.intersection.arrived)
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_env -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.simulation.scenarios`)

- [ ] **Step 3: `scenarios.py`, JSON-Dateien und `env.py` implementieren**

`TrafficEnv.step` setzt vor jedem Schritt `intersection.arrival_rates = list(scenario.rates_at(elapsed))`. `load_scenarios` liest über `importlib.resources.files("smart_traffic") / "scenarios"`.

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m pip install -e . && python -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/smart_traffic/simulation/ src/smart_traffic/scenarios/ tests/test_env.py
git commit -m "Add scenarios and gym-style TrafficEnv"
```

### Task 3: Zustandskodierung und speicherbare Q-Tabelle

**Files:**
- Create: `src/smart_traffic/agents/state.py`
- Modify: `src/smart_traffic/agents/q_learning.py`
- Create: `tests/test_state.py`

**Interfaces:**
- Consumes: `Observation` (Task 1)
- Produces:
  - `QUEUE_BIN_EDGES = (1, 3, 6, 10, 15, 25)`; `queue_bin(n: int) -> int` = Anzahl Kanten ≤ n (0–6).
  - `elapsed_bin(green_elapsed: int, min_green: int) -> int`: 0 wenn < `min_green`, 1 wenn < 15, 2 wenn < 30, sonst 3.
  - `encode_state(obs: Observation, min_green: int) -> tuple[int, int, int, int]` = (Bin Summe Grünachse, Bin Summe Rotachse, `elapsed_bin`, `int(obs.clearance_remaining > 0)`).
  - `QLearningAgent.q_values(state) -> tuple[float, float]` (ohne die Tabelle zu verändern), `QLearningAgent.save(path) -> None`, `QLearningAgent.load(path) -> QLearningAgent` (classmethod). JSON: `{"alpha", "gamma", "epsilon", "q": [{"state": [...], "values": [h, w]}]}`; Zustände werden beim Laden wieder Tupel.
  - `QLearningAgent.act` liest nur noch über `q_values` und legt keine Einträge an; nur `update` schreibt in die Tabelle.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_state.py
class StateTests(unittest.TestCase):
    def test_queue_bins(self):
        cases = {0: 0, 1: 1, 2: 1, 3: 2, 5: 2, 6: 3, 9: 3, 10: 4, 14: 4, 15: 5, 24: 5, 25: 6, 100: 6}
        for n, b in cases.items():
            self.assertEqual(queue_bin(n), b)

    def test_elapsed_bins(self):
        self.assertEqual([elapsed_bin(t, 5) for t in (0, 4, 5, 14, 15, 29, 30, 99)], [0, 0, 1, 1, 2, 2, 3, 3])

    def test_state_is_relative_to_green_axis(self):
        a = Observation((2, 1, 8, 8), 0, 10, 0)
        b = Observation((8, 8, 2, 1), 1, 10, 0)
        self.assertEqual(encode_state(a, 5), (2, 5, 1, 0))
        self.assertEqual(encode_state(a, 5), encode_state(b, 5))
        self.assertEqual(encode_state(Observation((0,) * 4, 0, 0, 2), 5)[3], 1)

class PersistenceTests(unittest.TestCase):
    def test_roundtrip_preserves_decisions_and_unknown_states(self):
        agent = QLearningAgent(alpha=0.2, gamma=0.9, epsilon=0.3)
        agent.q[(1, 2, 1, 0)] = [-3.0, -1.5]
        agent.q[(0, 0, 0, 1)] = [-0.5, -0.5]
        with tempfile.TemporaryDirectory() as d:
            agent.save(Path(d) / "q.json")
            loaded = QLearningAgent.load(Path(d) / "q.json")
        self.assertEqual(dict(loaded.q), dict(agent.q))
        self.assertEqual((loaded.alpha, loaded.gamma, loaded.epsilon), (0.2, 0.9, 0.3))
        self.assertEqual(loaded.act((1, 2, 1, 0), training=False), 1)
        self.assertEqual(loaded.q_values((6, 6, 3, 0)), (0.0, 0.0))
        loaded.act((6, 6, 3, 0), training=False)
        self.assertNotIn((6, 6, 3, 0), loaded.q)
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_state -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.agents.state`)

- [ ] **Step 3: `state.py` und die drei Methoden in `q_learning.py` implementieren**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add src/smart_traffic/agents/ tests/test_state.py
git commit -m "Add relative state encoding and Q-table persistence"
```

### Task 4: Steuerungen – fester Plan je Achse, Faustregel, gelernte Ampel

**Files:**
- Modify: `src/smart_traffic/agents/fixed_time.py`
- Create: `src/smart_traffic/agents/actuated.py`, `src/smart_traffic/agents/learned.py`
- Create: `tests/test_controllers.py`

**Interfaces:**
- Consumes: `encode_state`, `QLearningAgent.q_values` (Task 3)
- Produces:
  - `FixedTimeAgent(green_ns: int = 15, green_ow: int | None = None)` – `green_ow` fällt auf `green_ns` zurück; `act(obs)` = 1 wenn keine Räumung und `green_elapsed >= ` Grünzeit der aktuellen Achse. `FixedTimeAgent(15)` im bestehenden Server funktioniert weiter.
  - `GapOutAgent().act(obs) -> int` = 1 genau dann, wenn Grünachse leer und auf der Rotachse mindestens ein Fahrzeug.
  - `LearnedController(agent: QLearningAgent, min_green: int)` mit `act(obs) -> int` (greedy, `training=False`) und `q_values(obs) -> tuple[float, float]`.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_controllers.py
class ControllerTests(unittest.TestCase):
    def test_fixed_plan_per_axis(self):
        agent = FixedTimeAgent(20, 8)
        self.assertEqual(agent.act(Observation((0,) * 4, 0, 19, 0)), 0)
        self.assertEqual(agent.act(Observation((0,) * 4, 0, 20, 0)), 1)
        self.assertEqual(agent.act(Observation((0,) * 4, 1, 8, 0)), 1)
        self.assertEqual(agent.act(Observation((0,) * 4, 1, 30, 2)), 0)
        self.assertEqual(FixedTimeAgent(12).act(Observation((0,) * 4, 1, 12, 0)), 1)

    def test_gap_out(self):
        rule = GapOutAgent()
        self.assertEqual(rule.act(Observation((0, 0, 3, 0), 0, 9, 0)), 1)
        self.assertEqual(rule.act(Observation((1, 0, 3, 0), 0, 9, 0)), 0)
        self.assertEqual(rule.act(Observation((0, 0, 0, 0), 0, 9, 0)), 0)
        self.assertEqual(rule.act(Observation((4, 0, 0, 0), 1, 9, 0)), 1)

    def test_learned_controller_is_greedy(self):
        agent = QLearningAgent(epsilon=1.0)
        obs = Observation((0, 0, 5, 5), 0, 10, 0)
        agent.q[encode_state(obs, 5)] = [-9.0, -2.0]
        ctrl = LearnedController(agent, 5)
        self.assertEqual([ctrl.act(obs) for _ in range(20)], [1] * 20)
        self.assertEqual(ctrl.q_values(obs), (-9.0, -2.0))
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_controllers -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.agents.actuated`)

- [ ] **Step 3: Implementieren**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS (inkl. `ServerTests`)

- [ ] **Step 5: Commit**

```bash
git add src/smart_traffic/agents/ tests/test_controllers.py
git commit -m "Add per-axis fixed plan, gap-out rule and learned controller"
```

### Task 5: Episodenlauf, Kennzahlen und Seed-Bereiche

**Files:**
- Create: `src/smart_traffic/evaluation/seeds.py`, `src/smart_traffic/evaluation/runner.py`
- Create: `tests/test_runner.py`

**Interfaces:**
- Consumes: `TrafficEnv`, `Scenario` (Task 2), Controller-Protokoll (Task 2/4)
- Produces:
  - `VALIDATION_SEEDS = tuple(range(1000, 1020))`, `TEST_SEEDS = tuple(range(2000, 2050))`, `TRAINING_RUN_SEEDS = (1, 2, 3, 4, 5)`, `EPISODE_SEED_RANGE = (1_000_000, 2_000_000)`.
  - `EpisodeMetrics` (frozen dataclass): `mean_wait: float` (= `total_wait / arrived`, 0.0 ohne Ankünfte), `total_wait: int`, `p95_wait: float` (Nearest-Rank über `all_waits()`, 0.0 wenn leer), `lane_max_wait: tuple[int, int, int, int]`, `guard_interventions: int`, `departed: int`, `residual_queue: int`, `arrived: int`; `as_dict() -> dict`.
  - `run_episode(controller, scenario: Scenario, seed: int, sim: SimulationConfig = SimulationConfig()) -> EpisodeMetrics`.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_runner.py
NO_RULES = SimulationConfig((0, 0, 0, 0), max_green=10**6, max_wait=10**6, startup_loss=0)
class Hold:
    def act(self, obs): return 0

class RunnerTests(unittest.TestCase):
    def test_waiting_vehicles_count_at_horizon(self):
        scenario = Scenario("s", "S", 10, ((10, (0, 0, 1, 0)),))
        m = run_episode(Hold(), scenario, 0, NO_RULES)
        self.assertEqual((m.arrived, m.departed, m.residual_queue), (10, 0, 10))
        self.assertEqual(m.total_wait, 55)
        self.assertAlmostEqual(m.mean_wait, 5.5)
        self.assertEqual(m.p95_wait, 10)
        self.assertEqual(m.lane_max_wait, (0, 0, 10, 0))

    def test_same_seed_same_metrics(self):
        s = load_scenarios()["normal"].truncated(300)
        self.assertEqual(run_episode(FixedTimeAgent(10), s, 1000), run_episode(FixedTimeAgent(10), s, 1000))
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_runner -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.evaluation.runner`)

- [ ] **Step 3: `seeds.py` und `runner.py` implementieren**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add src/smart_traffic/evaluation/ tests/test_runner.py
git commit -m "Add episode runner, metrics and seed ranges"
```

### Task 6: Trainingsschleife mit Zwischenständen und Lernkurve

**Files:**
- Create: `src/smart_traffic/training/__init__.py`, `src/smart_traffic/training/loop.py`
- Create: `tests/test_training.py`

**Interfaces:**
- Consumes: `TrafficEnv`, `Scenario.jittered` (Task 2), `encode_state`, `QLearningAgent` (Task 3), `LearnedController` (Task 4), `run_episode`, `EPISODE_SEED_RANGE`, `VALIDATION_SEEDS` (Task 5)
- Produces:
  - `TrainingConfig` (frozen dataclass): `episodes=500, alpha=0.1, gamma=0.98, epsilon_start=1.0, epsilon_end=0.05, jitter=0.15, checkpoints=(0, 50, 500), eval_every=10, eval_scenario="rushhour_ns", eval_seeds=(1000, 1001, 1002)`.
  - `epsilon_at(config: TrainingConfig, episode: int) -> float` – linear von `epsilon_start` (Episode 0) bis `epsilon_end` (Episode `episodes - 1`).
  - `TrainingResult(agent: QLearningAgent, curve: list[tuple[int, float]])` – Lernkurve: (abgeschlossene Episoden, mittlere Wartezeit greedy auf `eval_scenario` über `eval_seeds`), beginnend bei 0, dann alle `eval_every` Episoden und am Ende, ohne doppelte Einträge.
  - `train(config: TrainingConfig, seed: int, scenarios: dict[str, Scenario], sim: SimulationConfig = SimulationConfig(), on_checkpoint: Callable[[int, QLearningAgent], None] | None = None) -> TrainingResult`.

Ablauf je Episode: `rng = random.Random(seed)` einmal pro Training; Szenario gleichverteilt aus `sorted(scenarios)`, dann `.jittered(rng, config.jitter)`, Episoden-Seed `rng.randrange(*EPISODE_SEED_RANGE)`; Agent-Seed = `seed`. Pro Schritt `agent.update(state, action, reward, next_state, terminated=terminated)` (Schlüsselwort!) mit dem `terminated` aus `TrafficEnv.step`. `on_checkpoint(k, agent)` nach `k` abgeschlossenen Episoden für jedes `k` in `checkpoints` (k = 0 vor dem Training).

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_training.py
ALTERNATING = Scenario("alt", "Alt", 300, tuple(
    (60 * (i + 1), (0, 0, 0.5, 0.5) if i % 2 == 0 else (0.5, 0.5, 0, 0)) for i in range(5)))
TINY = TrainingConfig(episodes=3, checkpoints=(0, 2, 3), eval_every=1, eval_scenario="alt", eval_seeds=(1000,))

class TrainingTests(unittest.TestCase):
    def test_epsilon_schedule(self):
        cfg = TrainingConfig(episodes=11)
        self.assertEqual(epsilon_at(cfg, 0), 1.0)
        self.assertAlmostEqual(epsilon_at(cfg, 5), 0.525)
        self.assertAlmostEqual(epsilon_at(cfg, 10), 0.05)

    def test_training_is_deterministic(self):
        a = train(TINY, 7, {"alt": ALTERNATING})
        b = train(TINY, 7, {"alt": ALTERNATING})
        self.assertEqual(dict(a.agent.q), dict(b.agent.q))
        self.assertEqual(a.curve, b.curve)
        self.assertEqual([k for k, _ in a.curve], [0, 1, 2, 3])

    def test_checkpoints(self):
        seen = []
        train(TINY, 7, {"alt": ALTERNATING}, on_checkpoint=lambda k, ag: seen.append((k, len(ag.q))))
        self.assertEqual([k for k, _ in seen], [0, 2, 3])
        self.assertEqual(seen[0][1], 0)

    def test_truncation_is_not_terminal(self):
        flags = []
        original = QLearningAgent.update
        def spy(self, *args, terminated=False):
            flags.append(terminated)
            return original(self, *args, terminated=terminated)
        with mock.patch.object(QLearningAgent, "update", spy):
            train(TINY, 7, {"alt": ALTERNATING})
        self.assertEqual(len(flags), 3 * 300)
        self.assertFalse(any(flags))

    def test_learns_to_switch_toward_waiting_traffic(self):
        cfg = TrainingConfig(episodes=40, checkpoints=(), eval_every=40, eval_scenario="alt", eval_seeds=(1000,))
        result = train(cfg, 3, {"alt": ALTERNATING})
        ctrl = LearnedController(result.agent, 5)
        self.assertEqual(ctrl.act(Observation((0, 0, 5, 5), 0, 10, 0)), 1)
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_training -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.training`)

- [ ] **Step 3: `training/loop.py` implementieren**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS. Besteht nur `test_learns_to_switch_toward_waiting_traffic` nicht, zuerst Update-Regel und Zustandskodierung prüfen; erst danach darf die Episodenzahl in diesem Test auf höchstens 100 steigen.

- [ ] **Step 5: Laufzeit messen**

Run: `python -c "import time; from smart_traffic.training.loop import *; from smart_traffic.simulation.scenarios import load_scenarios; t=time.time(); train(TrainingConfig(episodes=5, checkpoints=(), eval_every=5), 1, load_scenarios()); print(round((time.time()-t)/5, 2), 's/Episode')"`
Expected: Zahl notieren. Liegt sie über 0.5 s/Episode (500 Episoden × 5 Läufe > 20 min), den Engpass in `Intersection.step` beheben (z. B. Wartezeit-Erhöhung pro Fahrzeug) und den Befund in der Commit-Message festhalten.

- [ ] **Step 6: Commit**

```bash
git add src/smart_traffic/training/ tests/test_training.py
git commit -m "Add Q-learning training loop with checkpoints and learning curve"
```

### Task 7: Feste Pläne einstellen (Tagesplan und bester Plan je Szenario)

**Files:**
- Create: `src/smart_traffic/evaluation/tuning.py`
- Create: `tests/test_tuning.py`

**Interfaces:**
- Consumes: `FixedTimeAgent` (Task 4), `run_episode` (Task 5)
- Produces:
  - `DAY_WEIGHTS = {"normal": 0.75, "rushhour_ns": 0.125, "rushhour_ow": 0.125}`
  - `FixedPlan(green_ns: int, green_ow: int, score: float)` (frozen dataclass) mit `controller() -> FixedTimeAgent` und `as_dict() -> dict`.
  - `plan_score(green_ns: int, green_ow: int, scenarios: dict[str, Scenario], weights: dict[str, float], seeds: Sequence[int], sim: SimulationConfig = SimulationConfig()) -> float` = Σ Gewicht × Mittel der `mean_wait` über `seeds`.
  - `tune_fixed_plan(scenarios, weights, seeds, sim=SimulationConfig(), coarse_step: int = 5, refine_radius: int = 4) -> FixedPlan` – Grobraster `range(min_green, max_green + 1, coarse_step)` für beide Achsen, dann alle Paare im Abstand ≤ `refine_radius` um das beste (begrenzt auf [min_green, max_green]); bei Gleichstand kürzerer Umlauf (`ns + ow`), dann kleineres `ns`. `ValueError`, wenn ein Gewichtsschlüssel kein Szenario ist.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_tuning.py
ASYM = {"a": Scenario("a", "A", 600, ((600, (0.4, 0.4, 0.05, 0.05)),))}
class TuningTests(unittest.TestCase):
    def test_asymmetric_demand_gets_longer_main_green(self):
        plan = tune_fixed_plan(ASYM, {"a": 1.0}, (1000, 1001), coarse_step=10, refine_radius=2)
        self.assertGreater(plan.green_ns, plan.green_ow)
        self.assertAlmostEqual(plan.score, plan_score(plan.green_ns, plan.green_ow, ASYM, {"a": 1.0}, (1000, 1001)))

    def test_deterministic_and_validated(self):
        args = (ASYM, {"a": 1.0}, (1000,))
        self.assertEqual(tune_fixed_plan(*args, coarse_step=20, refine_radius=1),
                         tune_fixed_plan(*args, coarse_step=20, refine_radius=1))
        with self.assertRaises(ValueError):
            tune_fixed_plan(ASYM, {"b": 1.0}, (1000,))
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_tuning -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.evaluation.tuning`)

- [ ] **Step 3: `tuning.py` implementieren**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add src/smart_traffic/evaluation/tuning.py tests/test_tuning.py
git commit -m "Add grid search for day plan and per-scenario fixed plans"
```

### Task 8: Vergleich, Grafiken, CLI und CI

**Files:**
- Create: `src/smart_traffic/evaluation/compare.py`, `src/smart_traffic/evaluation/plots.py`, `scripts/reproduce.sh`
- Modify: `src/smart_traffic/cli.py`, `pyproject.toml`, `.github/workflows/ci.yml`
- Create: `tests/test_evaluation.py`, `tests/test_cli.py`

**Interfaces:**
- Consumes: alles aus Task 2–7
- Produces:
  - `evaluate(factories: dict[str, Callable[[str], Controller]], scenarios: dict[str, Scenario], seeds: Sequence[int], sim=SimulationConfig()) -> list[dict]` – pro (Steuerung, Szenario, Seed) eine Zeile `{"controller", "scenario", "seed", **metrics.as_dict()}`; die Factory bekommt den Szenarionamen und liefert eine frische Steuerung.
  - `summarize(rows: list[dict], baseline: str) -> dict` – `summary[scenario][controller] = {"mean_wait", "mean_wait_std", "improvement", "improvement_std", "win_rate", "max_lane_wait", "guard_interventions"}`. `improvement` = Mittel der gepaarten `1 - c / b` (gleicher Seed), `win_rate` = Anteil Seeds mit `c < b`, `max_lane_wait` = Maximum über Seeds und Zufahrten, `guard_interventions` = Mittel. Für die Baseline selbst `improvement = 0.0`, `win_rate = 0.0`. Streuungen sind Stichproben-Standardabweichungen, 0.0 bei nur einem Seed. Benötigt aus den Zeilen nur `mean_wait`, `lane_max_wait`, `guard_interventions`.
  - `pick_median_run(values: dict[int, float]) -> int` – Schlüssel mit Wert am nächsten am Median; bei Gleichstand der kleinste Schlüssel. (Plan 2 nutzt dieselbe Funktion für den Demo-Seed.)
  - `plots.py`: `plot_learning_curves(curves: dict[int, list[tuple[int, float]]], baseline_wait: float, path)` (Mittelwert über die Läufe mit Band Min–Max, waagrechte Linie = Tagesplan auf `rushhour_ns`), `plot_mean_wait(summary: dict, path)`, `plot_fairness(summary: dict, path)`; importiert matplotlib erst in der Funktion, ohne matplotlib `RuntimeError("Für Grafiken: pip install -e .[analysis]")`. Achsen und Legenden deutsch; Steuerungen über Beschriftung unterscheidbar, nicht nur über Farbe.
  - CLI `smart-traffic <befehl>`; gemeinsame Optionen `--episode-seconds N` (kürzt alle Szenarien per `truncated`) und `--max-seeds N` (erste N Seeds der jeweiligen Liste):
    - `simulate --steps 300 --seed 42` – bisheriges Verhalten (feste Ampel, JSON-Ausgabe).
    - `tune --out models/plans.json [--coarse-step 5]` – nutzt `VALIDATION_SEEDS`; schreibt `{"weights": DAY_WEIGHTS, "seeds": [...], "tagesplan": FixedPlan.as_dict(), "best": {szenario: FixedPlan.as_dict()}}`.
    - `train --runs 1 2 3 4 5 --episodes 500 --checkpoints 0 50 500 --out models` – schreibt `models/run{seed}/q_ep{k:04d}.json` je Zwischenstand und `models/run{seed}/curve.json`.
    - `evaluate --models models --out outputs/evaluation [--figures docs/results]` – nutzt `TEST_SEEDS`; liest `models/plans.json` und alle Verzeichnisse `models/run*`; Steuerungen `tagesplan`, `bester_plan` (Plan je Szenario aus `plans.json`), `faustregel` (`GapOutAgent`) und `agent_run{seed}` (höchster Zwischenstand je Lauf). Schreibt `rows.json` und `summary.json` mit `{"baseline": "tagesplan", "runs": {seed: summary-Ausschnitt des Agenten}, "demo_run": int, "summary": summarize(...)}`. `demo_run` = `pick_median_run` über die `improvement` der Läufe in `rushhour_ns`. Mit `--figures`: drei PNGs (`lernkurve.png`, `wartezeit.png`, `fairness.png`) und `summary.md` (deutsche Tabelle: Szenario × Steuerung mit mittlerer Wartezeit ± Streuung, Verbesserung, Gewinnquote, längste Wartezeit, Schutz-Eingriffe; Demo-Agent).
  - `scripts/reproduce.sh`: `set -euo pipefail`; `tune`, `train`, `evaluate --figures docs/results` mit Standardwerten.
  - `pyproject.toml`: `[project.optional-dependencies] analysis = ["matplotlib>=3.8"]`.
  - CI: `pip install -e .[analysis]`; Tests; `smart-traffic simulate --steps 300 --seed 42`.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_evaluation.py
def row(c, seed, wait, lanes=(1, 2, 3, 4), guard=0):
    return {"controller": c, "scenario": "s", "seed": seed, "mean_wait": wait,
            "lane_max_wait": list(lanes), "guard_interventions": guard}

class CompareTests(unittest.TestCase):
    def test_summarize_pairs_by_seed(self):
        rows = [row("base", 1, 10), row("base", 2, 20), row("ag", 1, 5, guard=2), row("ag", 2, 25, (9, 0, 0, 0))]
        s = summarize(rows, "base")["s"]
        self.assertAlmostEqual(s["ag"]["improvement"], 0.125)
        self.assertAlmostEqual(s["ag"]["win_rate"], 0.5)
        self.assertEqual(s["ag"]["max_lane_wait"], 9)
        self.assertAlmostEqual(s["ag"]["guard_interventions"], 1.0)
        self.assertEqual((s["base"]["improvement"], s["base"]["win_rate"]), (0.0, 0.0))

    def test_pick_median_run(self):
        self.assertEqual(pick_median_run({1: 0.1, 2: 0.3, 3: 0.2}), 3)
        self.assertEqual(pick_median_run({4: 0.1, 2: 0.3}), 2)

    def test_seed_sets_disjoint(self):
        low, high = EPISODE_SEED_RANGE
        self.assertFalse(set(VALIDATION_SEEDS) & set(TEST_SEEDS))
        self.assertTrue(all(not low <= s < high for s in VALIDATION_SEEDS + TEST_SEEDS + TRAINING_RUN_SEEDS))

    @unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib fehlt")
    def test_plots_write_png(self):
        ...  # je Funktion eine Datei in einem TemporaryDirectory schreiben; Datei existiert und ist > 1 kB
```

```python
# tests/test_cli.py
class CliTests(unittest.TestCase):
    def test_cli_pipeline_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            quick = ["--episode-seconds", "120", "--max-seeds", "2"]
            main(["tune", "--out", f"{d}/plans.json", "--coarse-step", "20", *quick])
            plans = json.loads(Path(d, "plans.json").read_text())
            self.assertEqual(plans["seeds"], [1000, 1001])
            self.assertEqual(set(plans["best"]), {"normal", "rushhour_ns", "rushhour_ow"})
            main(["train", "--runs", "1", "2", "--episodes", "2", "--checkpoints", "0", "2", "--out", d, *quick])
            self.assertTrue(Path(d, "run1", "q_ep0002.json").exists())
            main(["evaluate", "--models", d, "--out", f"{d}/eval", *quick])
            summary = json.loads(Path(d, "eval", "summary.json").read_text())
            self.assertIn(summary["demo_run"], (1, 2))
            self.assertEqual(set(summary["summary"]["normal"]),
                             {"tagesplan", "bester_plan", "faustregel", "agent_run1", "agent_run2"})
            rows = json.loads(Path(d, "eval", "rows.json").read_text())
            self.assertEqual({r["seed"] for r in rows}, {2000, 2001})

    def test_simulate_keeps_old_output(self):
        out = io.StringIO()
        with redirect_stdout(out):
            main(["simulate", "--steps", "50", "--seed", "42"])
        self.assertEqual(json.loads(out.getvalue())["controller"], "fixed_time")
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `python -m unittest tests.test_evaluation tests.test_cli -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.evaluation.compare`)

- [ ] **Step 3: `compare.py`, `plots.py`, `cli.py` (Subcommands mit `main(argv: list[str] | None = None)`), `reproduce.sh`, `pyproject.toml` und CI umsetzen**

- [ ] **Step 4: Tests laufen lassen**

Run: `python -m pip install -e .[analysis] && python -m unittest discover -s tests -v`
Expected: alle PASS, `test_plots_write_png` läuft (nicht übersprungen)

- [ ] **Step 5: Commit**

```bash
git add src/ tests/ scripts/reproduce.sh pyproject.toml .github/workflows/ci.yml
git commit -m "Add evaluation, plots, tune/train/evaluate CLI and CI"
```

### Task 9: Dokumentation, Gesamtlauf und Prüfpunkt

**Files:**
- Modify: `README.md`, `docs/design.md`, `docs/roadmap.md`, `configs/README.md`
- Create: `models/` (Q-Tabellen, Lernkurven, `plans.json` – versioniert), `docs/results/` (`summary.md`, PNGs, `README.md` – versioniert)

**Interfaces:**
- Consumes: CLI aus Task 8

- [ ] **Step 1: Doku anpassen**

README: Schnellstart mit `simulate`, `tune`, `train`, `evaluate`, `scripts/reproduce.sh`, `pip install -e .[analysis]`; Struktur um `training/`, `scenarios/`, `models/`, `docs/results/` ergänzen. `docs/design.md`: neue Regeln (Anfahrverlust, Maximalgrün, Wartezeit-Schutz) unter „Erste Simulationsversion“ nachtragen; „Offene Entscheidungen“ durch Verweis auf die Spec ersetzen. `docs/roadmap.md`: erledigte Punkte abhaken, Replay/Widget/Präsentation als nächste Pakete. `configs/README.md`: Szenarien liegen in `src/smart_traffic/scenarios/`.

- [ ] **Step 2: Gesamtlauf im Hintergrund starten**

Run: `bash scripts/reproduce.sh 2>&1 | tee outputs/reproduce.log`
Expected: endet ohne Fehler; `models/plans.json`, `models/run{1..5}/q_ep{0000,0050,0500}.json`, `docs/results/summary.md` und drei PNGs existieren. Laufzeit notieren.

- [ ] **Step 3: Erfolgskriterien prüfen und festhalten**

`docs/results/README.md` (deutsch) mit Laufzeit, Tagesplan-Grünzeiten, Auslastung der Hauptachse in `rushhour_ns` unter dem Tagesplan (`0.33 / ((green_ns − startup_loss) / (green_ns + green_ow + 2 · clearance))`, Kalibrierziel 0.85–0.95 aus Spec 6.2), Demo-Agent und je Kriterium aus Spec §8 Zahl + erfüllt/nicht erfüllt:
- Rushhour (`rushhour_ns` und `rushhour_ow`, Demo-Agent): `improvement` > 0, `win_rate` ≥ 0.9, `improvement` > `improvement_std` des Agenten über die fünf Läufe.
- Normal: `improvement` > 0 und kleiner als in beiden Rushhour-Szenarien.
- Fairness: `max_lane_wait` aller Steuerungen; `guard_interventions` des Demo-Agenten im Mittel < 1 pro Stunde.
- Ehrlichkeit: Abstand zu `bester_plan` und `faustregel` je Szenario, unkommentiert ausgewiesen.

- [ ] **Step 4: Commit**

```bash
git add README.md docs/ configs/README.md models/
git commit -m "Run full evaluation and document results against success criteria"
```

- [ ] **Step 5: Prüfpunkt – an Sheyla berichten**

Ergebnisse je Kriterium zusammenfassen. Ist ein Rushhour-Kriterium verfehlt: anhalten, Befund und Vorschläge (Klassen, γ, Episodenzahl) vorlegen und nicht eigenständig nachjustieren. Gewichte und Raster des Tagesplans bleiben in jedem Fall unverändert.
