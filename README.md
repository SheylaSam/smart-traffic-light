# Smart Traffic Light 🚦

Adaptive Ampelsteuerung mit tabellarischem Q-Learning. Semesterprojekt im Modul Reinforcement Learning.

## Forschungsfrage

Kann eine lernende Ampel die durchschnittliche Wartezeit gegenüber einer sinnvoll abgestimmten festen Schaltung reduzieren, ohne einzelne Fahrtrichtungen zu benachteiligen?

## Umfang und aktueller Stand

Eine Kreuzung mit vier Zufahrten, zunächst ausschliesslich Geradeausverkehr. Die beiden gegenüberliegenden Zufahrten werden jeweils gemeinsam freigegeben. Mindestgrün (5 s), Räumung (3 s), Maximalgrün (60 s), Wartezeit-Schutz (90 s) und Anfahrverlust (2 s) sind feste Regeln, die nicht gelernt werden und für jede Steuerung gelten.

Das Repository enthält eine diskrete Warteschlangensimulation mit individueller Wartezeitmessung, Szenarien als JSON, eine Gym-artige Umgebung (`reset`/`step`), einen tabellarischen Q-Learning-Agenten mit Training und Lernkurve, drei Vergleichssteuerungen (Tagesplan, bester fester Plan je Szenario, verkehrsabhängige Faustregel), eine Auswertung über viele Seeds mit Grafiken und eine interaktive Browseransicht. Alle Zahlen lassen sich mit einem Befehl aus Seeds neu erzeugen; die Ergebnisse und die Prüfung gegen die Erfolgskriterien stehen in [docs/results/README.md](docs/results/README.md).

Noch offen sind der Replay-Export, das Widget für die Präsentation und die Hazu-Präsentation selbst (siehe [docs/roadmap.md](docs/roadmap.md)). Die Simulation ist ein vereinfachtes Lernmodell, keine validierte Verkehrsplanung.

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

Drei Schritte, die aufeinander aufbauen. Alle Standardwerte (Gewichte, Raster, Seeds, Episodenzahl) sind festgelegt; die Schritte lassen sich auch einzeln wiederholen:

```bash
smart-traffic tune                             # feste Pläne einstellen -> models/plans.json
smart-traffic train                            # 5 Trainingsläufe -> models/run<SEED>/, models/training.json
smart-traffic evaluate --figures docs/results  # 50 Test-Seeds -> outputs/evaluation/, Grafiken und summary.md
bash scripts/reproduce.sh                      # alle drei Schritte nacheinander
```

- `tune` sucht per Rastersuche auf den Validierungs-Seeds 1000–1019 den besten festen Plan: den **Tagesplan** (ein Plan für alle Szenarien, gewichtet 0.75 normal / 0.125 Rushhour Nord–Süd / 0.125 Rushhour Ost–West) und je Szenario einen **besten Plan**.
- `train` trainiert je Lauf-Seed (Standard 1–5) einen Agenten über 500 Episoden mit zufällig gezogenem Szenario. Gespeichert werden die Q-Tabellen nach 0, 50 und 500 Episoden (`q_ep0000.json`, `q_ep0050.json`, `q_ep0500.json`) und die Lernkurve (`curve.json`). Die letzte Episode wird immer gespeichert. `models/training.json` beschreibt den fertigen Lauf; bricht ein Training ab, bleibt keine solche Datei zurück.
- `evaluate` vergleicht Tagesplan, bester Plan, Faustregel und die Agenten der Läufe aus `training.json` (jeweils der Stand nach der letzten Episode) auf den Test-Seeds 2000–2049. Jede Episode bekommt eine frisch geladene Steuerung. Die Test-Seeds werden nie zum Einstellen oder Trainieren verwendet. `--figures ORDNER` schreibt zusätzlich drei PNG-Grafiken und `summary.md`; die Rohdaten (`rows.json`, `summary.json`) landen in `outputs/evaluation/` und werden nicht versioniert.

Für einen schnellen Probelauf, der `models/` und `docs/results/` nicht berührt (die Zahlen sind nicht vergleichbar mit dem Gesamtlauf):

```bash
smart-traffic tune --episode-seconds 120 --max-seeds 2 --out outputs/probe/plans.json
smart-traffic train --episode-seconds 120 --max-seeds 2 --episodes 20 --checkpoints 0 10 --out outputs/probe
smart-traffic evaluate --episode-seconds 120 --max-seeds 2 --models outputs/probe --out outputs/probe/evaluation
```

## Struktur

```text
src/smart_traffic/
  simulation/       # Kreuzung, Szenario-Lader, Umgebung (reset/step) und feste Regeln
  scenarios/        # Szenarien als JSON (Paketdaten: normal, rushhour_ns, rushhour_ow)
  agents/           # Feste Steuerung, Faustregel, Zustandskodierung, Q-Learning
  training/         # Trainingsschleife mit Zwischenständen und Lernkurve
  evaluation/       # Rastersuche, Testläufe, Kennzahlen, Grafiken
  visualization/    # Lokaler HTTP-Server und Browseransicht
  cli.py            # Befehle simulate, tune, train, evaluate
configs/            # Hinweise zu den Szenarien
models/             # Pläne, Q-Tabellen und Lernkurven des Gesamtlaufs (versioniert)
docs/results/       # Ergebnisse: README mit Prüfung der Erfolgskriterien, summary.md, Grafiken
scripts/            # reproduce.sh: tune, train und evaluate nacheinander
notebooks/          # Explorative Analysen; Kernlogik bleibt in src/
tests/              # Tests für Regeln, Umgebung, Lernalgorithmus, Auswertung und CLI
docs/               # Modellannahmen, Roadmap, Spec und Umsetzungsplan
outputs/            # Lokale Rohergebnisse, nicht versioniert
```

## Zusammenarbeit

- Kleine Änderungen auf eigenen Branches, z. B. `codex/traffic-scenarios`.
- Änderungen über Pull Requests besprechen.
- Gemeinsame Schnittstellen und Annahmen zuerst in `docs/` festhalten.
- Keine Zugangsdaten, virtuellen Umgebungen oder grossen Ergebnisdateien committen.

Die nächsten Arbeitspakete stehen in [docs/roadmap.md](docs/roadmap.md), die Modellannahmen in [docs/design.md](docs/design.md) und das Gesamtkonzept in der [Spec](docs/superpowers/specs/2026-10-31-lernende-ampel-design.md).
