# Vergleich der Steuerungen

Test-Seeds 2000–2049 (50 Seeds). Baseline ist `tagesplan`; Verbesserung und Gewinnquote sind je Seed gegen die Baseline gepaart (Gewinnquote: Anteil der Seeds mit tieferer mittlerer Wartezeit, in Klammern als Anzahl), ± ist die Stichproben-Standardabweichung über die Seeds. Je kleiner Wartezeit, längste Wartezeit und Schutz-Eingriffe, desto besser.

Je Richtung (Nord/Süd = Zufahrten Nord und Süd, Ost/West = Ost und West): Ø Wartezeit ist die Wartezeit aller Fahrzeuge, die auf dieser Achse angekommen sind (noch wartende eingeschlossen), geteilt durch ihre Anzahl, gemittelt über die Seeds; längste Wartezeit ist das Maximum über alle Seeds und beide Zufahrten der Achse. Schutz-Eingriffe: jeder erzwungene Wechsel zählt einmal, abgelehnte Wechselwünsche zählen höchstens einmal je Grünphase; Mittel pro Episode (1 Stunde).

Demo-Agent: `agent_run5` (Lauf, dessen Verbesserung in Rushhour Nord–Süd dem Median der Läufe am nächsten liegt).

| Szenario | Steuerung | Mittlere Wartezeit (s) | Verbesserung | Gewinnquote | Ø Wartezeit Nord/Süd (s) | Ø Wartezeit Ost/West (s) | Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) | Schutz-Eingriffe (Ø je Episode) |
|---|---|---|---|---|---|---|---|---|---|
| Normaler Verkehr | tagesplan | 8,8 ± 0,2 | – | – | 8,8 | 8,8 | 23 | 24 | 0,00 |
| Normaler Verkehr | bester_plan | 7,2 ± 0,2 | 17,8 % ± 2,5 | 100 % (50 von 50) | 7,3 | 7,2 | 30 | 32 | 0,00 |
| Normaler Verkehr | faustregel | 6,5 ± 0,1 | 26,3 % ± 2,1 | 100 % (50 von 50) | 6,5 | 6,5 | 20 | 22 | 0,00 |
| Normaler Verkehr | agent_run1 | 6,5 ± 0,1 | 25,6 % ± 2,4 | 100 % (50 von 50) | 6,5 | 6,6 | 26 | 25 | 0,00 |
| Normaler Verkehr | agent_run2 | 6,5 ± 0,1 | 25,7 % ± 2,3 | 100 % (50 von 50) | 6,5 | 6,5 | 26 | 25 | 0,00 |
| Normaler Verkehr | agent_run3 | 6,7 ± 0,1 | 23,4 % ± 1,9 | 100 % (50 von 50) | 6,7 | 6,8 | 37 | 38 | 0,00 |
| Normaler Verkehr | agent_run4 | 6,7 ± 0,1 | 23,8 % ± 1,8 | 100 % (50 von 50) | 6,7 | 6,8 | 47 | 46 | 0,00 |
| Normaler Verkehr | agent_run5 (Demo-Agent) | 6,5 ± 0,1 | 26,2 % ± 2,1 | 100 % (50 von 50) | 6,5 | 6,5 | 25 | 37 | 0,00 |
| Rushhour Nord–Süd | tagesplan | 15,6 ± 1,7 | – | – | 17,6 | 8,4 | 87 | 23 | 0,00 |
| Rushhour Nord–Süd | bester_plan | 7,5 ± 0,2 | 51,8 % ± 5,2 | 100 % (50 von 50) | 5,2 | 15,7 | 19 | 80 | 0,00 |
| Rushhour Nord–Süd | faustregel | 7,0 ± 0,1 | 54,7 % ± 4,6 | 100 % (50 von 50) | 6,4 | 9,1 | 19 | 31 | 0,00 |
| Rushhour Nord–Süd | agent_run1 | 7,3 ± 0,1 | 52,9 % ± 4,7 | 100 % (50 von 50) | 6,3 | 10,9 | 27 | 55 | 0,00 |
| Rushhour Nord–Süd | agent_run2 | 7,3 ± 0,1 | 52,9 % ± 4,8 | 100 % (50 von 50) | 6,5 | 10,2 | 26 | 47 | 0,00 |
| Rushhour Nord–Süd | agent_run3 | 6,8 ± 0,2 | 56,2 % ± 4,8 | 100 % (50 von 50) | 5,5 | 11,4 | 28 | 54 | 0,00 |
| Rushhour Nord–Süd | agent_run4 | 6,4 ± 0,2 | 58,3 % ± 4,5 | 100 % (50 von 50) | 5,3 | 10,5 | 23 | 60 | 0,00 |
| Rushhour Nord–Süd | agent_run5 (Demo-Agent) | 7,0 ± 0,1 | 55,0 % ± 4,6 | 100 % (50 von 50) | 6,3 | 9,4 | 22 | 68 | 0,00 |
| Rushhour Ost–West | tagesplan | 15,4 ± 1,9 | – | – | 8,4 | 17,3 | 23 | 95 | 0,04 |
| Rushhour Ost–West | bester_plan | 7,5 ± 0,2 | 50,7 % ± 5,5 | 100 % (50 von 50) | 15,7 | 5,2 | 66 | 20 | 0,00 |
| Rushhour Ost–West | faustregel | 7,0 ± 0,1 | 53,8 % ± 4,9 | 100 % (50 von 50) | 9,1 | 6,5 | 32 | 21 | 0,00 |
| Rushhour Ost–West | agent_run1 | 7,3 ± 0,2 | 51,8 % ± 5,1 | 100 % (50 von 50) | 10,9 | 6,3 | 60 | 27 | 0,00 |
| Rushhour Ost–West | agent_run2 | 7,3 ± 0,1 | 51,8 % ± 5,0 | 100 % (50 von 50) | 10,2 | 6,5 | 46 | 25 | 0,00 |
| Rushhour Ost–West | agent_run3 | 6,8 ± 0,2 | 55,6 % ± 4,6 | 100 % (50 von 50) | 11,3 | 5,5 | 49 | 28 | 0,00 |
| Rushhour Ost–West | agent_run4 | 6,5 ± 0,2 | 57,5 % ± 4,3 | 100 % (50 von 50) | 10,4 | 5,4 | 68 | 25 | 0,00 |
| Rushhour Ost–West | agent_run5 (Demo-Agent) | 7,0 ± 0,1 | 54,2 % ± 5,0 | 100 % (50 von 50) | 9,4 | 6,3 | 66 | 26 | 0,00 |
