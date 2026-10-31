# Vergleich der Steuerungen

Test-Seeds 2000–2049 (50 Seeds). Baseline ist `tagesplan`; Verbesserung und Gewinnquote sind je Seed gegen die Baseline gepaart, ± ist die Stichproben-Streuung über die Seeds. Je kleiner Wartezeit, längste Wartezeit und Schutz-Eingriffe, desto besser.

Demo-Agent: `agent_run5` (Lauf mit der mittleren Verbesserung in `rushhour_ns`).

| Szenario | Steuerung | Mittlere Wartezeit (s) | Verbesserung | Gewinnquote | Längste Wartezeit (s) | Schutz-Eingriffe (Ø) |
|---|---|---|---|---|---|---|
| normal | tagesplan | 8,8 ± 0,2 | – | – | 24 | 0,0 |
| normal | bester_plan | 7,2 ± 0,2 | 17,8 % ± 2,5 | 100 % | 32 | 0,0 |
| normal | faustregel | 6,5 ± 0,1 | 26,3 % ± 2,1 | 100 % | 22 | 0,0 |
| normal | agent_run1 | 6,5 ± 0,1 | 25,6 % ± 2,4 | 100 % | 26 | 0,0 |
| normal | agent_run2 | 6,5 ± 0,1 | 25,7 % ± 2,3 | 100 % | 26 | 0,0 |
| normal | agent_run3 | 6,7 ± 0,1 | 23,4 % ± 1,9 | 100 % | 38 | 0,0 |
| normal | agent_run4 | 6,7 ± 0,1 | 23,8 % ± 1,8 | 100 % | 47 | 0,0 |
| normal | agent_run5 (Demo-Agent) | 6,5 ± 0,1 | 26,2 % ± 2,1 | 100 % | 37 | 0,0 |
| rushhour_ns | tagesplan | 15,6 ± 1,7 | – | – | 87 | 0,0 |
| rushhour_ns | bester_plan | 7,5 ± 0,2 | 51,8 % ± 5,2 | 100 % | 80 | 0,0 |
| rushhour_ns | faustregel | 7,0 ± 0,1 | 54,7 % ± 4,6 | 100 % | 31 | 0,0 |
| rushhour_ns | agent_run1 | 7,3 ± 0,1 | 52,9 % ± 4,7 | 100 % | 55 | 0,0 |
| rushhour_ns | agent_run2 | 7,3 ± 0,1 | 52,9 % ± 4,8 | 100 % | 47 | 0,0 |
| rushhour_ns | agent_run3 | 6,8 ± 0,2 | 56,2 % ± 4,8 | 100 % | 54 | 0,0 |
| rushhour_ns | agent_run4 | 6,4 ± 0,2 | 58,3 % ± 4,5 | 100 % | 60 | 0,0 |
| rushhour_ns | agent_run5 (Demo-Agent) | 7,0 ± 0,1 | 55,0 % ± 4,6 | 100 % | 68 | 0,0 |
| rushhour_ow | tagesplan | 15,4 ± 1,9 | – | – | 95 | 0,0 |
| rushhour_ow | bester_plan | 7,5 ± 0,2 | 50,7 % ± 5,5 | 100 % | 66 | 0,0 |
| rushhour_ow | faustregel | 7,0 ± 0,1 | 53,8 % ± 4,9 | 100 % | 32 | 0,0 |
| rushhour_ow | agent_run1 | 7,3 ± 0,2 | 51,8 % ± 5,1 | 100 % | 60 | 0,0 |
| rushhour_ow | agent_run2 | 7,3 ± 0,1 | 51,8 % ± 5,0 | 100 % | 46 | 0,0 |
| rushhour_ow | agent_run3 | 6,8 ± 0,2 | 55,6 % ± 4,6 | 100 % | 49 | 0,0 |
| rushhour_ow | agent_run4 | 6,5 ± 0,2 | 57,5 % ± 4,3 | 100 % | 68 | 0,0 |
| rushhour_ow | agent_run5 (Demo-Agent) | 7,0 ± 0,1 | 54,2 % ± 5,0 | 100 % | 66 | 0,0 |
