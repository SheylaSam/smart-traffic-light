# Replay-Export und Widget – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aus den trainierten Modellen entstehen pro Präsentationskapitel vorberechnete Läufe (Replays) und daraus vier eigenständige HTML-Widgets, die das Duell „Feste Ampel gegen lernende Ampel“ im Hazu-Hausstil abspielen.

**Architecture:** `replay/record.py` zeichnet eine Episode sekundengenau spaltenweise auf. `replay/chapters.py` wählt pro Kapitel den typischen Test-Seed (Median-Regel) und baut die Kapitel-Daten aus `models/` und den Auswertungsdateien von `evaluate`. `replay/build.py` setzt die Daten in eine HTML-Vorlage (`replay/player.html`, alles inline) und schreibt `docs/widget/kapitel-1.html` … `kapitel-4.html`. Der Player rechnet nichts nach, er spielt nur ab.

**Tech Stack:** Python ≥ 3.10 (Standardbibliothek), `unittest`; Widget: ein HTML-Dokument mit Inline-CSS/JS, Canvas, optional Lato über Google Fonts.

**Spec:** [docs/superpowers/specs/2026-10-31-lernende-ampel-design.md](../specs/2026-10-31-lernende-ampel-design.md) – vor allem §4 (Kapitel), §6.7 (Demo-Läufe, Replay-Export), §6.8 (Widget).

**Vorgänger:** Plan [2026-10-31-kern-training-auswertung.md](2026-10-31-kern-training-auswertung.md) ist gemergt (PR #12). Ergebnisse: `docs/results/`.

**Bewusst nicht in diesem Plan:** Der lokale Server, der denselben Player mit frisch berechneten Läufen für beliebige Seeds ausliefert (Spec 6.8, „Soll“). Die Rückfallebene ohne Internet ist bereits erfüllt, weil die gebauten Widgets eigenständige Dateien sind, die lokal im Browser laufen. Der Server-Teil kommt als eigenes Issue.

## Global Constraints

- Python ≥ 3.10; keine neuen Laufzeit-Abhängigkeiten; Tests mit `unittest` (`.venv/bin/python -W error -m unittest discover -s tests -v`).
- Es wird nicht neu eingestellt oder trainiert: Grundlage sind `models/` (Manifest, `plans.json`, Q-Tabellen) und die Ausgaben von `smart-traffic evaluate` (`outputs/evaluation/rows.json`, `summary.json`).
- Ein Replay ist exakt die ausgewertete Episode: gleicher Seed, gleiche (ggf. gekürzte) Szenarien wie bei `evaluate`, frisch geladener Agent pro Replay.
- Demo-Seed je Kapitel = Test-Seed, dessen gepaarte Verbesserung des Demo-Agenten gegen den Tagesplan dem Median am nächsten liegt (`pick_median_run`). Das Widget sagt das: „Typischer Lauf (Median aus 50 Testläufen)“.
- Replay-Fenster: die ersten 900 simulierten Sekunden der Episode (`REPLAY_SECONDS = 900`), höchstens die Episodendauer.
- Kapitel: 1 = `normal`, 2–4 = `rushhour_ns`; Gegner in allen Kapiteln ist der Tagesplan.
- Widget: ein einziges HTML-Dokument, CSS/JS inline, keine Netzwerkanfragen ausser optional Google Fonts (Lato) mit Fallback „Helvetica Neue“, Arial; läuft offline als Datei. Daten höchstens 1 MB pro Widget.
- Widget-Grösse: inline in Hazu rund 750 × 422 px, bühnenfüllend 16:9, im Hochformat rund 390 px breit – überall lesbar, ohne Scrollen auf 750 × 422 (`html, body` 100vw/100vh, `overflow: hidden`).
- Hazu-Hausstil: Schrift Lato; Hell-Modus; Farben `#4073D6` primär, `#2C5BA8` Hover, `#43a047` Erfolg, `#ef6c00` Warnung, `#d32f2f` Fehler, `#333` Text, `#666` sekundär, `#f8f9fa` Hintergrund, `#fff` Karten, `#e8e8e8` Rahmen; Radius 8 px Karten, 4 px Eingaben.
- Rot/Grün stehen nur für Signale. Die beiden Steuerungen werden über Beschriftung (und in Diagrammen Linienstil/Marker) unterschieden, nie nur über Farbe.
- Texte für Menschen deutsch, Schweizer Schreibweise (ss, kein ß); Bezeichner englisch. Commit-Messages englisch wie bisher.

## Review Focus

1. Das Replay muss genau die ausgewertete Episode sein, sonst zeigt die Präsentation einen anderen Lauf als die Tabelle. → Task 2, `test_replay_reproduces_evaluated_episode`.
2. Die Signalanzeige während der Räumung (1 s Gelb für die bisherige Grünachse, danach alle Rot) muss der Regel der Umgebung entsprechen. → Task 1, `test_signal_codes_follow_clearance_rule`.
3. Eingebettete Daten dürfen die Seite nicht brechen (z. B. `</script>`, U+2028 in Texten). → Task 3, `test_embedding_is_script_safe`.
4. Veraltete Auswertungsdateien (andere Läufe als im Manifest, oder Modelle, die nach `evaluate` neu eingestellt oder trainiert wurden) dürfen nicht stillschweigend verwendet werden. → Task 2, `test_refuses_stale_evaluation`, `test_refuses_rows_that_the_episodes_do_not_reproduce`, `test_refuses_an_agent_trained_again_with_the_same_run_seeds`, `test_export_replays_refuses_plans_tuned_again_after_evaluate`.
5. Das Widget muss bei 750 × 422 und 390 px Breite ohne Überlauf lesbar sein. → Task 4, Sichtprüfung im Browser in beiden Grössen (Controller).

---

### Task 1: Episode aufzeichnen

**Files:**
- Create: `src/smart_traffic/replay/__init__.py`, `src/smart_traffic/replay/record.py`
- Create: `tests/test_record.py`

**Interfaces:**
- Consumes: `TrafficEnv`, `Scenario` (`simulation/`), `SimulationConfig`, `LearnedController.q_values(obs)`, Controller-Protokoll `act(obs) -> int`.
- Produces:
  - `SIGNAL_LABELS = ("Grün Nord/Süd", "Grün Ost/West", "Gelb Nord/Süd", "Gelb Ost/West", "Alle Rot")` – Code = Index.
  - `signal_code(intersection: Intersection) -> int` – Zustand des zuletzt simulierten Sekundenintervalls: Grün → `last_axis`; Räumung → `2 + last_axis`, wenn `clearance_remaining == config.clearance - 1` (erste Räumungssekunde), sonst `4`.
  - `record_episode(controller, scenario: Scenario, seed: int, sim: SimulationConfig = SimulationConfig(), seconds: int | None = None) -> dict` – `seconds=None` heisst ganze Episode; sonst die ersten `seconds` Sekunden (`ValueError` wenn < 1 oder > Dauer). Rückgabe (alle Listen Länge `seconds`, Werte nach der jeweiligen Sekunde):
    `{"seconds": int, "queues": [[int]]×4 (je Zufahrt), "signal": [int], "departures": [int] (Bitmaske, Bit i = Zufahrt i fuhr ab), "action": [int] (Anfrage der Steuerung vor dem Schritt), "total_wait": [int] (kumuliert, Fzg·s), "max_wait": [[int], [int]] (laufendes Maximum je Achse N/S, O/W), "guard": [int] (kumulierte Schutz-Eingriffe)}` und nur bei Steuerungen mit `q_values`: `"q": [[hold, switch]]` (auf 2 Nachkommastellen gerundet, Q-Werte der Beobachtung vor der Aktion).
  - `first_seconds(record: dict, seconds: int) -> dict` – die ersten `seconds` Sekunden einer Aufzeichnung, genau wie `record_episode(..., seconds)` (`ValueError` wenn < 1 oder > `record["seconds"]`).

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_record.py
QUIET = SimulationConfig((0, 0, 0, 0), startup_loss=0)
class SwitchAt5:
    def act(self, obs): return int(obs.green_elapsed >= 5)

class RecordTests(unittest.TestCase):
    def test_signal_codes_follow_clearance_rule(self):
        s = Scenario("q", "Q", 12, ((12, (0, 0, 0, 0)),))
        r = record_episode(SwitchAt5(), s, 0, QUIET)
        self.assertEqual(r["signal"][:12], [0, 0, 0, 0, 0, 2, 4, 4, 1, 1, 1, 1])

    def test_columns_and_departure_bitmask(self):
        s = Scenario("d", "D", 6, ((6, (1, 0, 1, 0)),))
        r = record_episode(SwitchAt5(), s, 0, QUIET)
        self.assertEqual(r["seconds"], 6)
        self.assertEqual(len(r["queues"]), 4)
        self.assertTrue(all(len(col) == 6 for col in (*r["queues"], r["signal"], r["departures"],
                                                       r["action"], r["total_wait"], *r["max_wait"], r["guard"])))
        self.assertEqual(r["departures"][0], 0b0001)
        self.assertEqual(r["queues"][2][:3], [1, 2, 3])
        self.assertNotIn("q", r)
        json.dumps(r)

    def test_full_length_matches_run_episode(self):
        s = load_scenarios()["rushhour_ns"].truncated(600)
        r = record_episode(FixedTimeAgent(16), s, 2000)
        m = run_episode(FixedTimeAgent(16), s, 2000)
        self.assertEqual(r["total_wait"][-1], m.total_wait)
        self.assertEqual([r["max_wait"][0][-1], r["max_wait"][1][-1]],
                         [max(m.lane_max_wait[:2]), max(m.lane_max_wait[2:])])
        self.assertEqual(r["guard"][-1], m.guard_interventions)

    def test_window_and_q_values(self):
        agent = QLearningAgent()
        agent.q[(0, 0, 0, 0)] = [-1.234, -2.0]
        s = load_scenarios()["normal"].truncated(120)
        r = record_episode(LearnedController(agent, 5), s, 2000, seconds=30)
        self.assertEqual(r["seconds"], 30)
        self.assertEqual(len(r["q"]), 30)
        self.assertEqual(r["q"][0], [-1.23, -2.0])
        for bad in (0, 121):
            with self.assertRaises(ValueError):
                record_episode(FixedTimeAgent(16), s, 2000, seconds=bad)
```

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `.venv/bin/python -m unittest tests.test_record -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.replay`)

- [ ] **Step 3: `record.py` implementieren**

Episode über `TrafficEnv` laufen lassen (gleich wie `run_episode`: `obs, _ = env.reset(seed)`, dann `env.step(controller.act(obs))`); Q-Werte vor `act` lesen. Abfahrten je Sekunde aus der Differenz von `intersection.lane_departed`.

- [ ] **Step 4: Tests laufen lassen**

Run: `.venv/bin/python -W error -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add src/smart_traffic/replay/ tests/test_record.py
git commit -m "Record episodes second by second for replays"
```

### Task 2: Kapitel-Daten exportieren

**Files:**
- Create: `src/smart_traffic/evaluation/artifacts.py`, `src/smart_traffic/replay/chapters.py`
- Modify: `src/smart_traffic/cli.py` (Lesen von Manifest/Plänen über `artifacts.py`; `evaluate` schreibt zusätzlich `seeds`, `episode_seconds`, `curve_baseline` in `summary.json`; neuer Befehl `export-replays`)
- Create: `tests/test_chapters.py`; Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: `record_episode` (Task 1), `pick_median_run`, `summarize` (`evaluation/compare.py`), `QLearningAgent.load`, `LearnedController`, `FixedTimeAgent`, `load_scenarios`, `Scenario.truncated`.
- Produces:
  - `artifacts.py`: `read_manifest(models: Path) -> dict`, `read_plans(models: Path) -> dict`, `qtable_path(models: Path, run: int, episode: int) -> Path`, `read_curve(models: Path, run: int) -> list[tuple[int, float]]` – fehlende oder unvollständige Dateien → `FileNotFoundError` mit deutscher Meldung, die den Pfad nennt. `cli.py` nutzt sie und wandelt Fehler in `parser.error` um (bestehendes Verhalten und Meldungen der Tests bleiben).
  - `summary.json` von `evaluate` enthält zusätzlich `"seeds": [int]`, `"episode_seconds": int | null`, `"curve_baseline": float` (die Tagesplan-Linie der Lernkurve, bisher nur intern berechnet).
  - `chapters.py`:
    - `REPLAY_SECONDS = 900`
    - `CHAPTERS` (Tupel aus Dicts mit `number`, `title`, `caption`, `scenario`), wörtlich:
      1. `"Normaler Verkehr"`, `"Gleichmässiger Verkehr aus allen Richtungen. Schon hier gibt die feste Ampel immer wieder Grün, obwohl drüben niemand kommt."`, `"normal"`
      2. `"Rushhour"`, `"Nord–Süd ist voll. Achte auf „Grün für niemanden“: Die feste Ampel gibt der leeren Querstrasse oft Grün, die lernende viel seltener."`, `"rushhour_ns"`
      3. `"Die Ampel lernt"`, `"Derselbe Rushhour-Verkehr – die lernende Ampel nach 0, 50 und 500 Trainingsepisoden."`, `"rushhour_ns"`
      4. `"Fairness & Ergebnis"`, `"Wer zahlt den Preis? Längste Wartezeit je Richtung und das Ergebnis über alle Testläufe."`, `"rushhour_ns"`
    - `LABELS = {"tagesplan": "Feste Ampel (Tagesplan)", "bester_plan": "Bester fester Plan (je Szenario)", "faustregel": "Faustregel (verkehrsabhängig)", "agent": "Lernende Ampel"}`
    - `demo_seed(rows: list[dict], scenario: str, agent_key: str, baseline: str = "tagesplan") -> int` – gepaarte Verbesserung `1 - agent/baseline` je Seed, dann `pick_median_run`.
    - `build_chapters(models: Path, evaluation: Path, seconds: int = REPLAY_SECONDS, sim: SimulationConfig = SimulationConfig()) -> list[dict]` – liest Manifest, Pläne, `rows.json`, `summary.json`; `ValueError` (deutsch), wenn `summary.json["runs"]` nicht genau die Läufe des Manifests sind oder Dateien fehlen. Ausserdem wird jede Duell-Episode (Tagesplan und Demo-Agent im Demo-Seed) ganz gerechnet und muss mit `total_wait` und `guard_interventions` ihrer Zeile in `rows.json` enden, sonst `ValueError` mit Szenario, Seed, Steuerung und „passt nicht zu rows.json – erneut `smart-traffic evaluate` ausführen“ (Modelle nach `evaluate` neu eingestellt oder trainiert). Das Duell-Replay ist der Anfang genau dieser Episode (`first_seconds`). Szenarien werden mit `summary["episode_seconds"]` gekürzt wie bei `evaluate`; `seconds` wird auf die Episodendauer begrenzt.
    - Kapitel-Dict: `{"chapter", "title", "caption", "scenario": {"name", "label"}, "seed", "n_seeds", "selection": "Typischer Lauf: Seed <seed>, Verbesserung am nächsten am Median von <n> Testläufen", "seconds", "rules": {"min_green", "clearance", "max_green", "max_wait", "startup_loss"}, "hour": {"seconds", "tagesplan", "agent", "improvement", "wins", "n_seeds", "seed_improvement"}, "duel": [{"key": "tagesplan", "label", "replay"}, {"key": "agent", "label", "episodes", "replay"}]}`; `hour` aus `summary` des Kapitel-Szenarios (Agent = `agent_run<demo_run>`), `seed_improvement` = gepaarte Verbesserung des Demo-Seeds, `hour.seconds` = Dauer der ausgewerteten Episode (Szenariodauer nach dem Kürzen wie bei `evaluate`).
    - Nur Kapitel 3 zusätzlich: `"checkpoints": [{"episodes": k, "replay"}]` für alle Zwischenstände des Demo-Laufs aus dem Manifest (aufsteigend) und `"curve": {"episodes": [int], "mean": [float], "min": [float], "max": [float], "baseline": float}` über alle Läufe des Manifests, `baseline = summary["curve_baseline"]`.
    - Nur Kapitel 4 zusätzlich: `"results": {"scenario": {"name", "label"}, "rows": [{"key", "label", "mean_wait", "improvement", "wins", "n_seeds", "mean_wait_ns", "mean_wait_ow", "max_wait_ns", "max_wait_ow", "guard_interventions"}]}` für `tagesplan`, `bester_plan`, `faustregel`, Demo-Agent (Schlüssel `agent`) im Kapitel-Szenario.
    - Kapitel 2–4 nutzen denselben Demo-Seed.
  - CLI: `smart-traffic export-replays --models models --evaluation outputs/evaluation --out outputs/replays [--seconds 900]` → `kapitel-1.json` … `kapitel-4.json` (Ordner wird angelegt); fehlende Voraussetzungen → `parser.error` mit Hinweis „zuerst `smart-traffic evaluate` ausführen“.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_chapters.py – nutzt die schnelle Pipeline wie tests/test_cli.py
def quick_pipeline(d):  # tune → train → evaluate mit --episode-seconds 120 --max-seeds 2
    q = ["--episode-seconds", "120", "--max-seeds", "2"]
    main(["tune", "--out", f"{d}/plans.json", "--coarse-step", "20", *q])
    main(["train", "--runs", "1", "2", "--episodes", "2", "--checkpoints", "0", "1", "--out", d, *q])
    main(["evaluate", "--models", d, "--out", f"{d}/eval", *q])

class ChapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.d = cls.tmp.name
        with redirect_stdout(io.StringIO()):
            quick_pipeline(cls.d)
        cls.chapters = build_chapters(Path(cls.d), Path(cls.d, "eval"), seconds=60)

    def test_four_chapters_with_fixed_texts(self):
        self.assertEqual([c["chapter"] for c in self.chapters], [1, 2, 3, 4])
        self.assertEqual([c["scenario"]["name"] for c in self.chapters], ["normal", "rushhour_ns", "rushhour_ns", "rushhour_ns"])
        self.assertEqual(self.chapters[1]["title"], "Rushhour")
        self.assertEqual(self.chapters[1]["seed"], self.chapters[3]["seed"])

    def test_demo_seed_is_median_seed(self):
        rows = json.loads(Path(self.d, "eval", "rows.json").read_text())
        demo = json.loads(Path(self.d, "eval", "summary.json").read_text())["demo_run"]
        self.assertEqual(self.chapters[1]["seed"], demo_seed(rows, "rushhour_ns", f"agent_run{demo}"))

    def test_replay_reproduces_evaluated_episode(self):
        full = build_chapters(Path(self.d), Path(self.d, "eval"), seconds=10_000)
        rows = json.loads(Path(self.d, "eval", "rows.json").read_text())
        demo = json.loads(Path(self.d, "eval", "summary.json").read_text())["demo_run"]
        c = full[1]
        self.assertEqual(c["seconds"], 120)
        want = {(r["controller"]): r["total_wait"] for r in rows
                if r["scenario"] == "rushhour_ns" and r["seed"] == c["seed"]}
        self.assertEqual(c["duel"][0]["replay"]["total_wait"][-1], want["tagesplan"])
        self.assertEqual(c["duel"][1]["replay"]["total_wait"][-1], want[f"agent_run{demo}"])

    def test_chapter_extras(self):
        c3, c4 = self.chapters[2], self.chapters[3]
        self.assertEqual([k["episodes"] for k in c3["checkpoints"]], [0, 1, 2])
        self.assertEqual(c3["curve"]["episodes"][0], 0)
        self.assertIn("baseline", c3["curve"])
        self.assertEqual([r["key"] for r in c4["results"]["rows"]], ["tagesplan", "bester_plan", "faustregel", "agent"])
        self.assertEqual(self.chapters[0]["duel"][0]["replay"]["seconds"], 60)
        self.assertIn("q", self.chapters[0]["duel"][1]["replay"])

    def test_refuses_stale_evaluation(self):
        summary = Path(self.d, "eval", "summary.json"); original = summary.read_text()
        data = json.loads(original); data["runs"]["9"] = data["runs"]["1"]
        summary.write_text(json.dumps(data))
        try:
            with self.assertRaises(ValueError):
                build_chapters(Path(self.d), Path(self.d, "eval"), seconds=60)
        finally:
            summary.write_text(original)
```

In `tests/test_cli.py`: `test_export_replays_writes_four_files` (Pipeline + `export-replays --seconds 30` → `kapitel-1.json` … `kapitel-4.json`, gültiges JSON) und `test_export_replays_needs_evaluation` (ohne `summary.json` → Exit-Code 2, Meldung enthält „evaluate“); die bestehenden Tests bleiben grün, `summary.json` enthält jetzt `seeds`, `episode_seconds`, `curve_baseline`.

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `.venv/bin/python -m unittest tests.test_chapters tests.test_cli -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.replay.chapters`)

- [ ] **Step 3: `artifacts.py`, `chapters.py`, CLI-Änderungen implementieren**

Jedes Replay eines gelernten Agenten mit frisch geladenem `QLearningAgent.load(qtable_path(...))` (wie `evaluate`).

- [ ] **Step 4: Tests laufen lassen**

Run: `.venv/bin/python -W error -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add src/ tests/
git commit -m "Export chapter replays with median demo seeds"
```

### Task 3: Widget-Player und Build

**Files:**
- Create: `src/smart_traffic/replay/player.html` (Vorlage), `src/smart_traffic/replay/build.py`
- Modify: `pyproject.toml` (Package-Data `"smart_traffic.replay" = ["player.html"]`), `src/smart_traffic/cli.py` (Befehl `build-widget`)
- Create: `tests/test_build.py`

**Interfaces:**
- Consumes: Kapitel-Dicts genau im Format von Task 2.
- Produces:
  - Vorlage enthält genau einmal `<script id="replay-data" type="application/json">__REPLAY_DATA__</script>`.
  - `build.py`: `embed(chapter: dict) -> str` (JSON kompakt, `<` → `<`, `>` → `>`, `&` → `&`, U+2028/U+2029 escaped), `build_widget(chapter: dict, template: str | None = None) -> str` (Standard: Paket-Vorlage), `write_widgets(replays: Path, out: Path) -> list[Path]` (liest `kapitel-*.json`, schreibt `kapitel-<n>.html`; keine Kapitel → `FileNotFoundError` deutsch).
  - CLI: `smart-traffic build-widget --replays outputs/replays --out docs/widget`.

Der Player (alles in `player.html`, liest nur `#replay-data`):
- **Kopf:** „Kapitel N · Titel“, darunter die Caption; klein: `selection`.
- **Duell:** zwei Kreuzungen nebeneinander (Canvas), beschriftet mit den Labels aus `duel`. Je Zufahrt die Warteschlange als Fahrzeuge (bis 8 sichtbar, darüber „+N“), Signalleuchten je Zufahrt aus `signal` (Grün/Gelb/Rot), sichtbare Abfahrten aus `departures`. Hinweis „Grün für niemanden“ an einer Kreuzung, wenn Grün (Code 0/1), die Grünachse leer ist und auf der Rotachse jemand wartet.
- **Zähler:** unter jeder Kreuzung „Wartezeit bisher“ aus `total_wait` (Fzg·s, Tausendertrennzeichen), dazwischen der Unterschied in Prozent (`1 − agent/tagesplan`, erst ab 60 s anzeigen).
- **Steuerung:** Play/Pause, Tempo 1×/2×/4×/8×/16× (Start 8×), Neustart, Zeitregler zum Springen, Uhr „mm:ss / mm:ss“. Tastatur: Leertaste = Play/Pause.
- **Ende des Fensters:** Zeile „Nach M Minuten: −X % Wartezeit · Dieser Lauf über die ganze Stunde: −S % · Mittel über alle N Testläufe: −Y %“ mit X aus dem Fenster (`1 − agent/tagesplan` am Ende des Ausschnitts), S aus `hour.seed_improvement` und Y aus `hour.improvement`; „über die ganze Stunde“ nur bei `hour.seconds` = 3600, sonst „über die ganze Episode (<Dauer>)“.
- **„Details einblenden“:** Verlauf der Wartezeit beider Steuerungen bis zur aktuellen Sekunde (Linien unterscheiden sich durch Stil, nicht nur Farbe); längste Wartezeit je Richtung bisher (`max_wait`) für beide; für die lernende Ampel „Was denkt die Ampel?“: Q(halten), Q(wechseln) und die gewählte Aktion.
- **Kapitel 3:** Umschalter „0 / 50 / 500 Episoden“ (aus `checkpoints`) tauscht das Replay der lernenden Ampel und startet neu; Lernkurve (Mittel, Band Min–Max, gestrichelte Tagesplan-Linie `curve.baseline`, Markierung des gewählten Stands). Die y-Achse hat mindestens drei Schritte, und die Beschriftung des Stands berührt weder die Beschriftung noch die Linie des Tagesplans (sonst unter den Punkt bzw. an den linken Rand). Unter „Lernende Ampel“ steht einzeilig „nach <k> Episoden“.
- **Kapitel 4:** Ergebnistabelle aus `results.rows` (Steuerung, Ø Wartezeit, Verbesserung, „besser in X von N“, längste Wartezeit Nord/Süd und Ost/West, Schutz-Eingriffe) neben dem Duell; Balken der längsten Wartezeit je Richtung für beide Duell-Steuerungen.
- **Layout:** passt ohne Scrollen in 750 × 422; breiter (16:9) wächst mit; unter 500 px Breite stapeln sich die Kreuzungen, Bedienelemente mindestens 48 px hoch. Schriftgrössen mit `clamp()`.

- [ ] **Step 1: Tests schreiben**

```python
# tests/test_build.py
CHAPTER = {"chapter": 2, "title": "Rushhour", "caption": "x </script> y  ", "duel": []}

class BuildTests(unittest.TestCase):
    def test_template_has_single_placeholder(self):
        template = files("smart_traffic.replay").joinpath("player.html").read_text(encoding="utf-8")
        self.assertEqual(template.count("__REPLAY_DATA__"), 1)
        self.assertIn('<meta name="viewport"', template)

    def test_embedding_is_script_safe(self):
        html = build_widget(CHAPTER)
        self.assertNotIn("__REPLAY_DATA__", html)
        body = html.split('<script id="replay-data" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("</", body)
        self.assertNotIn(" ", body)
        self.assertEqual(json.loads(body), CHAPTER)

    def test_write_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "in").mkdir()
            for n in (1, 2):
                Path(d, "in", f"kapitel-{n}.json").write_text(json.dumps({**CHAPTER, "chapter": n}))
            paths = write_widgets(Path(d, "in"), Path(d, "out"))
            self.assertEqual([p.name for p in paths], ["kapitel-1.html", "kapitel-2.html"])
            with self.assertRaises(FileNotFoundError):
                write_widgets(Path(d, "out"), Path(d, "x"))
```

In `tests/test_cli.py`: `test_build_widget_from_export` (Pipeline → `export-replays --seconds 30` → `build-widget` → vier HTML-Dateien, jede < 1 MB, jede enthält die eingebetteten Kapitel-Daten).

- [ ] **Step 2: Tests laufen lassen, sie schlagen fehl**

Run: `.venv/bin/python -m unittest tests.test_build -v`
Expected: FAIL (`ModuleNotFoundError: smart_traffic.replay.build`)

- [ ] **Step 3: `build.py`, `player.html`, CLI und Package-Data umsetzen**

Nach `pip install -e .` neu installieren, damit die Vorlage als Package-Data gefunden wird.

- [ ] **Step 4: Tests laufen lassen**

Run: `.venv/bin/python -m pip install -e '.[analysis]' && .venv/bin/python -W error -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Beispiel bauen und Konsole prüfen**

Run: schnelle Pipeline in ein Temp-Verzeichnis, dann `export-replays --seconds 120` und `build-widget`; die vier Dateien mit einem Headless-Check oder zumindest `python -c` auf Grösse und eingebettetes JSON prüfen. Pfade der Beispiel-Widgets im Bericht nennen (der Controller prüft sie im Browser).

- [ ] **Step 6: Commit**

```bash
git add src/ tests/ pyproject.toml
git commit -m "Add replay widget player and build command"
```

### Task 4: Echte Widgets erzeugen und dokumentieren

**Files:**
- Create: `docs/widget/kapitel-1.html` … `kapitel-4.html`, `docs/widget/README.md`
- Modify: `scripts/reproduce.sh`, `README.md`, `docs/roadmap.md`, `docs/results/README.md` (Verweis auf die Widgets)

**Interfaces:**
- Consumes: CLI aus Task 2 und 3; `models/` unverändert.

- [ ] **Step 1: Auswertung und Export laufen lassen**

Run: `.venv/bin/smart-traffic evaluate --figures docs/results && .venv/bin/smart-traffic export-replays && .venv/bin/smart-traffic build-widget`
Expected: `docs/results/` byte-identisch zum Stand vorher (`git status` zeigt dort keine Änderung); vier Widgets in `docs/widget/`, jedes < 1 MB; Demo-Seeds der Kapitel im Bericht notieren.

- [ ] **Step 2: `scripts/reproduce.sh` um `export-replays` und `build-widget` ergänzen; README-Schnellstart und Struktur (`replay/`, `docs/widget/`) nachführen; `docs/roadmap.md` (Replay-Export und Widget erledigt; Server-Variante und Hazu-Präsentation offen); in `docs/results/README.md` auf die Widgets verweisen.**

- [ ] **Step 3: `docs/widget/README.md` (deutsch):** was die vier Dateien zeigen, dass sie offline im Browser laufen (Rückfallebene), wie sie in Hazu eingebettet werden (Upload als `index.html`, Einbettung in die Kapitel-Folie, `data-bleed="contain"`), welcher Seed je Kapitel gezeigt wird und warum (Median-Regel).

- [ ] **Step 4: Tests laufen lassen**

Run: `.venv/bin/python -W error -m unittest discover -s tests -v`
Expected: alle PASS

- [ ] **Step 5: Commit**

```bash
git add docs/ scripts/reproduce.sh README.md
git commit -m "Build the four chapter widgets and document them"
```

- [ ] **Step 6: Sichtprüfung (Controller)**

Jedes Widget im Browser bei 750 × 422, 1280 × 720 und 390 × 700 öffnen: abspielen, Tempo, Zeitregler, Details, Kapitel-3-Umschalter, Kapitel-4-Tabelle; Konsole ohne Fehler. Befunde gehen als Korrekturrunde an den Umsetzer von Task 3.
