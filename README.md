# Smart Traffic Light 🚦

Adaptive Ampelsteuerung mit tabellarischem Q-Learning. Semesterprojekt im Modul Reinforcement Learning.

## Forschungsfrage

Kann eine lernende Ampel die durchschnittliche Wartezeit gegenüber einer sinnvoll abgestimmten festen Schaltung reduzieren, ohne einzelne Fahrtrichtungen zu benachteiligen?

## Umfang und aktueller Stand

Eine Kreuzung mit vier Zufahrten, zunächst ausschliesslich Geradeausverkehr. Die beiden gegenüberliegenden Zufahrten werden jeweils gemeinsam freigegeben. Mindestgrün (5 s), Räumung (3 s), Maximalgrün (60 s), Wartezeit-Schutz (90 s) und Anfahrverlust (2 s) sind feste Regeln, die nicht gelernt werden und für jede Steuerung gelten.

Das Repository enthält eine diskrete Warteschlangensimulation mit individueller Wartezeitmessung, Szenarien als JSON, eine Gym-artige Umgebung (`reset`/`step`), einen tabellarischen Q-Learning-Agenten mit Training und Lernkurve, drei Vergleichssteuerungen (Tagesplan, bester fester Plan je Szenario, verkehrsabhängige Faustregel), eine Auswertung über viele Seeds mit Grafiken, eine interaktive Browseransicht und vier Präsentations-Widgets (Replays der festen gegen die lernende Ampel, siehe [Präsentations-Widgets](#präsentations-widgets)). Alle Zahlen lassen sich mit einem Befehl aus Seeds neu erzeugen; die Ergebnisse und die Prüfung gegen die Erfolgskriterien stehen in [docs/results/README.md](docs/results/README.md).

**Alles auf einen Blick:** Die Präsentation [`docs/praesentation/index.html`](docs/praesentation/index.html) ist eine eigenständige HTML-Seite. Datei herunterladen oder das Repo klonen und per Doppelklick öffnen: Dort sieht man Problem, Methode, alle vier Kapitel als 3D-Duell, die Entscheidung der Ampel und die Ergebnisse an einem Ort, ohne etwas zu installieren ([Anleitung](docs/praesentation/README.md)). Die Präsentation gibt es auch als [Video auf YouTube](https://youtu.be/AlJahsNtCC8) (gut 7 Minuten); was bewusst weggelassen wurde, steht in [docs/roadmap.md](docs/roadmap.md). Die Simulation ist ein vereinfachtes Lernmodell, keine validierte Verkehrsplanung.

## Schnellstart

Python 3.10 oder neuer. Simulation, Training und Auswertung der Zahlen brauchen keine externen Bibliotheken; matplotlib wird nur für die Grafiken benötigt (`[analysis]`).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[analysis]"        # ohne Grafiken genügt: python -m pip install -e .
smart-traffic simulate --steps 300 --seed 42  # feste Ampel einmal simulieren
python -m unittest discover -s tests -v
smart-traffic-ui
```

Browseransicht: http://127.0.0.1:8765 (lokal). Mit `Strg+C` den Server stoppen. Ein anderer Port ist über `smart-traffic-ui --port 8766` möglich.

Die Ansicht bietet Start/Pause, Neustart, 1–8-fache Wiedergabegeschwindigkeit, Verkehrsnachfrage je Achse, Grünzeit und Zufalls-Seed. Änderungen an Nachfrage, Grünzeit und Seed gelten nach „Übernehmen & neu starten“. Jeder Browserlauf hat einen eigenen Simulationszustand.

Kennzahlen: Durchsatz, aktuelle Warteschlangen, mittlere Wartezeit abgefahrener Fahrzeuge, längste bisherige Wartezeit inklusive wartender Fahrzeuge und kumulierte Wartezeit aller Fahrzeuge. Die Fahrzeuge werden grafisch zwischen diskreten Zuständen interpoliert; die Darstellung ist keine physikalische Verkehrssimulation.

`smart-traffic simulate` führt die feste Steuerung einmal aus und meldet Durchsatz, wartende Fahrzeuge und kumulierte Wartezeit. Gleiche Seeds erzeugen unabhängig von der Steuerung dieselben Fahrzeugankünfte.

## Training und Auswertung

Fünf Schritte, die aufeinander aufbauen. Alle Standardwerte (Gewichte, Raster, Seeds, Episodenzahl) sind festgelegt; die Schritte lassen sich auch einzeln wiederholen:

```bash
smart-traffic tune                             # feste Pläne einstellen -> models/plans.json
smart-traffic train                            # 5 Trainingsläufe -> models/run<SEED>/, models/training.json
smart-traffic evaluate --figures docs/results  # 50 Test-Seeds -> outputs/evaluation/, Grafiken und summary.md
smart-traffic export-replays                   # vier Kapitel-Replays -> outputs/replays/ (braucht evaluate)
smart-traffic build-widget                     # vier eigenständige Widgets -> docs/widget/
bash scripts/reproduce.sh                      # alle fünf Schritte nacheinander
```

- `tune` sucht per Rastersuche auf den Validierungs-Seeds 1000–1019 den besten festen Plan: den **Tagesplan** (ein Plan für alle Szenarien, gewichtet 0.75 normal / 0.125 Rushhour Nord–Süd / 0.125 Rushhour Ost–West) und je Szenario einen **besten Plan**.
- `train` trainiert je Lauf-Seed (Standard 1–5) einen Agenten über 500 Episoden mit zufällig gezogenem Szenario. Gespeichert werden die Q-Tabellen nach 0, 50 und 500 Episoden (`q_ep0000.json`, `q_ep0050.json`, `q_ep0500.json`) und die Lernkurve (`curve.json`). Die letzte Episode wird immer gespeichert. `models/training.json` beschreibt den fertigen Lauf; bricht ein Training ab, bleibt keine solche Datei zurück.
- `evaluate` vergleicht Tagesplan, bester Plan, Faustregel und die Agenten der Läufe aus `training.json` (jeweils der Stand nach der letzten Episode) auf den Test-Seeds 2000–2049. Jede Episode bekommt eine frisch geladene Steuerung. Die Test-Seeds werden nie zum Einstellen oder Trainieren verwendet. `--figures ORDNER` schreibt zusätzlich drei PNG-Grafiken und `summary.md`; die Rohdaten (`rows.json`, `summary.json`) landen in `outputs/evaluation/` und werden nicht versioniert.
- `export-replays` erzeugt aus den gespeicherten Modellen und der Auswertung vier Kapitel-Dateien (`kapitel-1.json` bis `kapitel-4.json`) in `outputs/replays/` (nicht versioniert): je Kapitel den typischen Test-Seed nach der Median-Regel, das Replay der festen und der lernenden Ampel mit denselben Autos und die Zahlen dazu. Es wird nichts neu trainiert. `--seconds` verkürzt die Replays (Standard: 900 s).
- `build-widget` setzt die Kapitel-Dateien in den Player `src/smart_traffic/replay/player.html` ein und schreibt `docs/widget/kapitel-1.html` bis `kapitel-4.html` (versioniert, je unter 1 MB).

Für einen schnellen Probelauf, der `models/` und `docs/results/` nicht berührt (die Zahlen sind nicht vergleichbar mit dem Gesamtlauf):

```bash
smart-traffic tune --episode-seconds 120 --max-seeds 2 --out outputs/probe/plans.json
smart-traffic train --episode-seconds 120 --max-seeds 2 --episodes 20 --checkpoints 0 10 --out outputs/probe
smart-traffic evaluate --episode-seconds 120 --max-seeds 2 --models outputs/probe --out outputs/probe/evaluation
```

## Experiment 2 (Varianten neben Lauf 1)

Ein zweites, vor dem Rechnen festgelegtes Experiment prüft die drei offenen Fragen aus Lauf 1: Konvergenz, Abstand zur Faustregel und Fairness gegenüber der Nebenstrasse. Versuchsplan: [docs/experiments/exp2-versuchsplan.md](docs/experiments/exp2-versuchsplan.md), Ergebnisse: [docs/results_exp2/README.md](docs/results_exp2/README.md).

| Variante | Änderung gegenüber Lauf 1 |
|---|---|
| A | 2000 statt 500 Trainingsepisoden |
| W | wie A, Zustand zusätzlich mit längster Wartezeit der roten Achse (4 Klassen) |
| F2, F10 | wie W, Belohnung zusätzlich −λ je Fahrzeug und Sekunde über 45 s Wartezeit (λ = 2 bzw. 10) |
| D | Deep Q-Network (numpy, Experience Replay, Target-Netz) auf dem ungerundeten Zustand, 300 Episoden |

```bash
python -m pip install -e ".[analysis,exp2]"   # exp2 bringt numpy für Variante D
smart-traffic-exp2 train                 # alle Varianten, je 5 Läufe -> models_exp2/<Variante>/run<SEED>/
smart-traffic-exp2 evaluate              # Test-Seeds 2000–2049 -> outputs/exp2/, docs/results_exp2/
```

Lauf 1 (`models/`, `docs/results/`, `docs/widget/`) bleibt unverändert und wird von Experiment 2 nur gelesen. Die Erweiterungen im Kern (`Observation.oldest_wait`, optionale `encoder`/`shaping` im Training) haben Standardwerte, mit denen `smart-traffic train` byte-identische Q-Tabellen und Lernkurven wie Lauf 1 erzeugt.

## Präsentations-Widgets

Zusätzlich zur Präsentation gibt es pro Kapitel ein eigenständiges Widget: Die feste Ampel (Tagesplan) und die lernende Ampel fahren nebeneinander mit denselben Autos, dazu Tempo, Zeitregler und Details. Jede Datei in [docs/widget/](docs/widget/) läuft als Datei ohne Server direkt im Browser; ohne Internet fällt nur die Schrift Lato (sonst von Google Fonts) auf Helvetica Neue oder Arial zurück. Was die Kapitel zeigen und welcher Seed warum gewählt wurde, steht in [docs/widget/README.md](docs/widget/README.md). Man braucht die Widgets nicht, um das Projekt anzuschauen: Die [Präsentation](docs/praesentation/README.md) zeigt dieselben aufgezeichneten Läufe als 3D-Duell. Die Widgets sind die flache Ansicht mit allen Details und die Quelle der Replay-Daten für die Präsentation.

**Q·CORE** ([`docs/widget/q-core.html`](docs/widget/q-core.html)) ist eine interaktive Live-Ansicht des Modells zum Selberausprobieren (keine Folie der Präsentation): Im Modus „Fahren“ entscheidet die trainierte Q-Tabelle live, und man sieht, was sie „denkt“. Im Modus „Training“ lernt die Ampel im Browser mit Belohnung, ε-greedy und Q-Update, mit Zeitlupe, Turbo und Lernkurve. Dazu gibt es eine geführte Demo in sechs Szenen. Datei herunterladen und im Browser öffnen, sie läuft ohne Server und ohne Internet. Details in [docs/widget/README.md](docs/widget/README.md#qcore-das-modell-live-erleben).

## Struktur

```text
src/smart_traffic/
  simulation/       # Kreuzung, Szenario-Lader, Umgebung (reset/step) und feste Regeln
  scenarios/        # Szenarien als JSON (Paketdaten: normal, rushhour_ns, rushhour_ow)
  agents/           # Feste Steuerung, Faustregel, Zustandskodierung, Q-Learning
  training/         # Trainingsschleife mit Zwischenständen und Lernkurve
  evaluation/       # Rastersuche, Testläufe, Kennzahlen, Grafiken
  visualization/    # Lokaler HTTP-Server und Browseransicht
  replay/           # Replay-Aufzeichnung, Kapitel-Export und Widget-Bau (Player-Vorlage player.html)
  cli.py            # Befehle simulate, tune, train, evaluate, export-replays, build-widget
configs/            # Hinweise zu den Szenarien
models/             # Pläne, Q-Tabellen und Lernkurven des Gesamtlaufs (versioniert)
models_exp2/        # Q-Tabellen und Lernkurven der Varianten aus Experiment 2
docs/praesentation/ # Präsentation (index.html) mit 3D-Duell und Anleitung, Text Grenzen & Ethik für den Bericht
docs/results/       # Ergebnisse: README mit Prüfung der Erfolgskriterien, summary.md, Grafiken
docs/results_exp2/  # Ergebnisse von Experiment 2
docs/widget/        # Die vier Kapitel-Widgets (kapitel-1.html bis kapitel-4.html) und ihre Anleitung
scripts/            # reproduce.sh (tune, train, evaluate, export-replays, build-widget) und Bau-Skripte der Präsentation und von Q·CORE
tests/              # Tests für Regeln, Umgebung, Lernalgorithmus, Auswertung und CLI
docs/               # Modellannahmen, Roadmap, Spec und Umsetzungsplan
outputs/            # Lokale Rohergebnisse, nicht versioniert
```

## Zusammenarbeit

- Kleine Änderungen auf eigenen Branches, z. B. `codex/traffic-scenarios`.
- Änderungen über Pull Requests besprechen.
- Gemeinsame Schnittstellen und Annahmen zuerst in `docs/` festhalten.
- Keine Zugangsdaten, virtuellen Umgebungen oder grossen Ergebnisdateien committen.

Die Arbeitspakete stehen in [docs/roadmap.md](docs/roadmap.md), die Modellannahmen in [docs/design.md](docs/design.md) und das Gesamtkonzept in der [Spec](docs/superpowers/specs/2026-10-31-lernende-ampel-design.md).
