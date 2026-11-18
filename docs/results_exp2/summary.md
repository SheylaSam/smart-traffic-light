# Experiment 2 – Ergebnistabellen

Test-Seeds 2000–2049 (50 Seeds), Baseline Tagesplan. Varianten: Mittel über ihre 5 Trainingsläufe, in Klammern schlechtester bis bester Lauf. Verbesserung gegen den Tagesplan, je Seed gepaart und dann über Seeds und Läufe gemittelt. Längste Wartezeit Nebenstrasse: Maximum über die 50 Seeds, gemittelt über die Läufe. Versuchsplan: [exp2-versuchsplan.md](../experiments/exp2-versuchsplan.md).

## Hypothesen

| Nr. | Hypothese | Ergebnis | Zahlen |
|---|---|---|---|
| H1 | Längeres Training stabilisiert die Lernkurve. | erfüllt | Spanne der Lernkurve im letzten Viertel: Lauf 1 4,85 s, A 4,55 s |
| H2 | Längeres Training reicht, um die Faustregel zu schlagen. | nicht erfüllt | Rushhour Nord–Süd: 4 von 5 Läufen besser als die Faustregel; Rushhour Ost–West: 3 von 5 Läufen besser als die Faustregel |
| H3 | Die Fairness-Strafe senkt die längste Wartezeit auf der Nebenstrasse. | nicht erfüllt | Rushhour Nord–Süd: längste Wartezeit Nebenstrasse W 58,8 s, F10 69,6 s; Rushhour Ost–West: längste Wartezeit Nebenstrasse W 59,0 s, F10 67,0 s |
| H4 | Fairness kostet wenig mittlere Wartezeit (F2 höchstens +5 % gegenüber W). | erfüllt | Rushhour Nord–Süd: mittlere Wartezeit W 6,88 s, F2 6,75 s (-1,8 %); Rushhour Ost–West: mittlere Wartezeit W 6,89 s, F2 6,78 s (-1,6 %) |
| H5 | Ein DQN auf dem ungerundeten Zustand übertrifft die Tabelle und die Faustregel. | nicht erfüllt | Rushhour Nord–Süd: 2 von 5 Läufen besser als A (Mittel), 3 von 5 besser als die Faustregel; Rushhour Ost–West: 3 von 5 Läufen besser als A (Mittel), 5 von 5 besser als die Faustregel |

## Normaler Verkehr

| Steuerung | Mittlere Wartezeit (s) | Verbesserung | Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) | Läufe besser als Faustregel |
|---|---|---|---|---|---|
| Tagesplan | 8,81 | – | 23 | 24 | – |
| Bester Plan je Szenario | 7,24 | 17,8 % | 30 | 32 | – |
| Faustregel | 6,49 | 26,3 % | 20 | 22 | – |
| Lauf 1 · 500 Episoden (Referenz) (Demo: Lauf 5) | 6,61 (6,49–6,74) | 25,0 % | 32 (25–47) | 34 (25–46) | 0 von 5 |
| A · 2000 Episoden (Demo: Lauf 4) | 7,40 (6,71–9,17) | 15,9 % | 34 (23–38) | 33 (23–38) | 0 von 5 |
| W · sieht Wartezeit (Demo: Lauf 5) | 7,49 (6,89–8,77) | 14,9 % | 45 (38–54) | 48 (38–61) | 0 von 5 |
| F2 · Fairness λ=2 (Demo: Lauf 4) | 6,89 (6,49–7,47) | 21,7 % | 39 (20–50) | 36 (22–46) | 0 von 5 |
| F10 · Fairness λ=10 (Demo: Lauf 3) | 7,35 (6,49–9,14) | 16,5 % | 37 (23–65) | 36 (22–48) | 1 von 5 |
| D · Deep Q-Network (Demo: Lauf 2) | 6,68 (6,48–6,85) | 24,1 % | 43 (20–68) | 43 (22–68) | 1 von 5 |

## Rushhour Nord–Süd

| Steuerung | Mittlere Wartezeit (s) | Verbesserung | Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) | Läufe besser als Faustregel |
|---|---|---|---|---|---|
| Tagesplan | 15,63 | – | 87 | 23 | – |
| Bester Plan je Szenario | 7,45 | 51,8 % | 19 | 80 | – |
| Faustregel | 7,01 | 54,7 % | 19 | 31 | – |
| Lauf 1 · 500 Episoden (Referenz) (Demo: Lauf 5) | 6,95 (6,45–7,28) | 55,1 % | 25 (22–28) | 57 (47–68) | 3 von 5 |
| A · 2000 Episoden (Demo: Lauf 4) | 6,93 (6,48–7,73) | 55,1 % | 24 (20–29) | 57 (38–67) | 4 von 5 |
| W · sieht Wartezeit (Demo: Lauf 5) | 6,88 (6,56–7,32) | 55,5 % | 27 (23–34) | 59 (43–82) | 4 von 5 |
| F2 · Fairness λ=2 (Demo: Lauf 4) | 6,75 (6,50–7,23) | 56,3 % | 24 (19–30) | 64 (50–80) | 3 von 5 |
| F10 · Fairness λ=10 (Demo: Lauf 3) | 7,04 (6,78–7,35) | 54,5 % | 25 (21–29) | 70 (60–80) | 3 von 5 |
| D · Deep Q-Network (Demo: Lauf 2) | 6,89 (6,68–7,09) | 55,4 % | 22 (20–26) | 65 (38–95) | 3 von 5 |

Nebenstrasse in diesem Szenario: Ost/West.

## Rushhour Ost–West

| Steuerung | Mittlere Wartezeit (s) | Verbesserung | Längste Wartezeit Nord/Süd (s) | Längste Wartezeit Ost/West (s) | Läufe besser als Faustregel |
|---|---|---|---|---|---|
| Tagesplan | 15,39 | – | 23 | 95 | – |
| Bester Plan je Szenario | 7,48 | 50,7 % | 66 | 20 | – |
| Faustregel | 7,02 | 53,8 % | 32 | 21 | – |
| Lauf 1 · 500 Episoden (Referenz) (Demo: Lauf 5) | 6,96 (6,46–7,32) | 54,2 % | 58 (46–68) | 26 (25–28) | 3 von 5 |
| A · 2000 Episoden (Demo: Lauf 4) | 6,97 (6,49–7,80) | 54,2 % | 59 (43–81) | 30 (21–45) | 3 von 5 |
| W · sieht Wartezeit (Demo: Lauf 5) | 6,89 (6,59–7,34) | 54,7 % | 59 (50–67) | 26 (22–29) | 4 von 5 |
| F2 · Fairness λ=2 (Demo: Lauf 4) | 6,78 (6,52–7,28) | 55,4 % | 79 (68–95) | 26 (23–27) | 3 von 5 |
| F10 · Fairness λ=10 (Demo: Lauf 3) | 7,06 (6,79–7,37) | 53,5 % | 67 (57–74) | 26 (21–28) | 3 von 5 |
| D · Deep Q-Network (Demo: Lauf 2) | 6,88 (6,70–7,02) | 54,7 % | 61 (36–89) | 24 (20–35) | 5 von 5 |

Nebenstrasse in diesem Szenario: Nord/Süd.
