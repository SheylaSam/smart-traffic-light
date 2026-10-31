# Szenarien

Die Szenarien liegen als JSON im Paket unter `src/smart_traffic/scenarios/` (Paketdaten, damit sie nach `pip install` mitkommen). Sie werden mit `load_scenarios()` geladen und von `tune`, `train` und `evaluate` verwendet.

Jede Datei beschreibt `name`, `label`, `duration` (Sekunden) und `phases`: eine Liste von Abschnitten mit `until` (Sekunde, exklusiv) und `rates` (Ankunftswahrscheinlichkeit pro Sekunde für Nord, Süd, Ost, West). Der letzte Abschnitt muss mit `duration` enden.

| Szenario | Nord/Süd | Ost/West | Zweck |
|---|---|---|---|
| `normal` | 0.13 | 0.13 | gleichmässiger Verkehr |
| `rushhour_ns` | 0.33 | 0.09 | Morgenspitze auf der Nord–Süd-Achse |
| `rushhour_ow` | 0.09 | 0.33 | Abendspitze auf der Ost–West-Achse |

Geplant: ein Szenario `wechsel` mit Wechsel der dominanten Achse während der Episode. Die Ankunftsraten und Seeds jedes Experiments sind durch die Szenario-Dateien und die Seed-Bereiche in `smart_traffic.evaluation.seeds` festgelegt.
