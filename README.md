# Smart Traffic Light 🚦

Adaptive Ampelsteuerung mit tabellarischem Q-Learning. Semesterprojekt im Modul Reinforcement Learning.

## Forschungsfrage

Kann eine lernende Ampel die durchschnittliche Wartezeit gegenüber einer sinnvoll abgestimmten festen Schaltung reduzieren, ohne einzelne Fahrtrichtungen zu benachteiligen?

## Umfang und aktueller Stand

Eine Kreuzung mit vier Zufahrten, zunächst ausschliesslich Geradeausverkehr. Die beiden gegenüberliegenden Zufahrten werden jeweils gemeinsam freigegeben. Mindestgrünzeiten sowie eine gemeinsame Gelb-/Räumungszeit sind feste Regeln.

Das Repository enthält eine erste diskrete Warteschlangensimulation, eine feste Vergleichssteuerung und einen Q-Learning-Baustein. Training, vollständige Evaluation und die visuelle Gegenüberstellung sind noch umzusetzen. Die Simulation ist ein vereinfachtes Lernmodell, keine validierte Verkehrsplanung.

## Schnellstart

Python 3.10 oder neuer; zur Laufzeit werden keine externen Bibliotheken benötigt.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
smart-traffic --steps 300 --seed 42
python -m unittest discover -s tests -v
```

Die CLI führt derzeit die feste Steuerung aus und meldet Durchsatz, wartende Fahrzeuge und kumulierte Wartezeit. Gleiche Seeds erzeugen unabhängig von der Steuerung dieselben Fahrzeugankünfte.

## Struktur

```text
src/smart_traffic/
  simulation/       # Kreuzung, Warteschlangen, Phasen und Sicherheitsregeln
  agents/           # Feste Steuerung und Q-Learning
  evaluation/       # Später: Metriken und Vergleiche über mehrere Seeds
  visualization/    # Später: Animation und Gegenüberstellung
  cli.py            # Startpunkt für reproduzierbare Läufe
configs/            # Dokumentierte Szenarioparameter
scripts/            # Später: Trainings- und Auswertungsläufe
notebooks/          # Explorative Analysen; Kernlogik bleibt in src/
tests/              # Tests für Übergänge und Lernalgorithmus
docs/               # Projektkonzept, Modellannahmen, Experimentplan
outputs/            # Lokale Ergebnisse, nicht versioniert
```

## Zusammenarbeit

- Kleine Änderungen auf eigenen Branches, z. B. `codex/traffic-scenarios`.
- Änderungen über Pull Requests besprechen.
- Gemeinsame Schnittstellen und Annahmen zuerst in `docs/` festhalten.
- Keine Zugangsdaten, virtuellen Umgebungen oder grossen Ergebnisdateien committen.

Die nächsten Arbeitspakete stehen in [docs/roadmap.md](docs/roadmap.md), die Modellannahmen in [docs/design.md](docs/design.md).
