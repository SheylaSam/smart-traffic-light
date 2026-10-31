#!/usr/bin/env bash
# Komplette Auswertung mit Standardwerten: Pläne einstellen, Agenten trainieren, vergleichen,
# Kapitel-Replays exportieren und daraus die Präsentations-Widgets bauen (docs/widget/).
# Voraussetzung: aktivierte venv mit `pip install -e ".[analysis]"`.
set -euo pipefail
cd "$(dirname "$0")/.."

smart-traffic tune
smart-traffic train
smart-traffic evaluate --figures docs/results
smart-traffic export-replays
smart-traffic build-widget
