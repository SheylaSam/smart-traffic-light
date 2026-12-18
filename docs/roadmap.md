# Arbeitspakete

- [x] Python-Paket, Git-Struktur und Projektkonzept anlegen
- [x] Minimale Kreuzung mit geschützten Phasenwechseln
- [x] Feste Vergleichssteuerung und Q-Learning-Baustein
- [x] Individuelle Wartezeiten und Wartezeit je Zufahrt erfassen
- [x] Lokale Browseransicht mit Animation, Steuerung und Live-Kennzahlen
- [x] Konfigurationsdateien laden und Szenarien mit wechselnder Nachfrage abbilden
- [x] Feste Regeln: Maximalgrün, Wartezeit-Schutz, Anfahrverlust
- [x] Zustandsdiskretisierung und Trainingsschleife implementieren
- [x] Q-Tabelle speichern und trainierte Policy ohne Exploration auswerten
- [x] Tagesplan und besten Plan je Szenario auf Validierungsdaten abstimmen
- [x] Reproduzierbare Experimente über mehrere Seeds ausführen (`smart-traffic tune | train | evaluate`, `scripts/reproduce.sh`)
- [x] Gesamtlauf, Ergebnisse und Prüfung der Erfolgskriterien dokumentieren ([docs/results/README.md](results/README.md))
- [x] Replay-Export: Demo-Läufe als JSON (Spec 6.7), `smart-traffic export-replays`
- [x] Widget: zwei Simulationen mit identischen Ankünften nebeneinander abspielen (Spec 6.8), `smart-traffic build-widget`, vier Kapitel-Widgets in [docs/widget/](widget/README.md)
- [x] Präsentation mit den vier Kapiteln (Spec 4): eigene HTML-Seite mit 3D-Ansichten, [docs/praesentation/](praesentation/README.md)
- [x] Grenzen, Ethik und Fazit für die Präsentation und den Bericht ausarbeiten ([Text für den Bericht](praesentation/grenzen-ethik.md))
- [x] Präsentation als Video aufnehmen ([Video auf YouTube](https://youtu.be/AlJahsNtCC8))
- [x] Experiment 2: Varianten A, W, F2, F10, D nach [Versuchsplan](experiments/exp2-versuchsplan.md), Ergebnisse in [results_exp2](results_exp2/README.md)

Alle Arbeitspakete sind erledigt.

## Bewusst nicht umgesetzt

- **Lokaler Server mit frisch berechneten Läufen für beliebige Seeds** (Spec 6.8 «Soll», Issue #17): Präsentation und Widgets spielen aufgezeichnete Läufe ab, die sich mit `scripts/reproduce.sh` aus Seeds neu erzeugen lassen. Für die Abgabe bringt ein Server keinen zusätzlichen Nachweis.
- **Szenario `wechsel`** (erst Nord–Süd-, dann Ost–West-lastig, Issue #10): war von Anfang an optional. Die beiden Rushhour-Szenarien decken beide Richtungen einzeln ab; Nachfrage, die sich über den Tag ändert, steht im Ausblick der Präsentation.
- **Kennzahl «Stunden weniger Warten pro Tag»** (Kann-Ziel der Spec, Issue #11): Die Präsentation nennt die Einsparung in Prozent und Sekunden pro Auto. Eine Hochrechnung auf einen ganzen Tag hätte eine Annahme zum Tagesverlauf gebraucht, die wir nicht gemessen haben.
