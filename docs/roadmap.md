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
- [ ] Soll (Spec 6.8), Issue #17: lokaler Server mit frisch berechneten Läufen für beliebige Seeds, derselbe Player
- [ ] Hazu-Präsentation mit den vier Kapiteln (Spec 4)
- [ ] Grenzen, Ethik und Fazit für die Präsentation und den Bericht ausarbeiten
- [ ] Optional: Szenario `wechsel` (erst Nord–Süd-, dann Ost–West-lastig)
- [x] Experiment 2: Varianten A, W, F2, F10, D nach [Versuchsplan](experiments/exp2-versuchsplan.md), Ergebnisse in [results_exp2](results_exp2/README.md)

Nächste Pakete sind die Hazu-Präsentation (die Widgets dort hochladen und einbetten) und der lokale Server mit frischen Läufen. Mögliche Aufteilung für zwei Personen: Server mit frischen Läufen (Issue #17) und Erprobung der Rückfallebene am Beamer / Präsentation und Texte. Schnittstellen und Ergebnisinterpretation gemeinsam bearbeiten.
