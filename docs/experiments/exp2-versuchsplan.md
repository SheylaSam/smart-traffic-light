# Experiment 2 – Versuchsplan (vor dem Rechnen festgelegt)

Stand: 18.11.2026 · Autor: Andrea (mit Claude) · Grundlage: [Spec](../superpowers/specs/2026-10-31-lernende-ampel-design.md), [Ergebnisse Lauf 1](../results/README.md)

Dieses Dokument wird **vor** dem ersten Trainingslauf von Experiment 2 geschrieben und danach nicht mehr verändert. Ergebnisse stehen getrennt in [`docs/results_exp2/`](../results_exp2/README.md). Der Gesamtlauf aus `models/` und `docs/results/` bleibt unverändert und ist die Referenz („Lauf 1“).

## 1. Warum ein zweites Experiment

Lauf 1 hat drei offene Fragen hinterlassen, die im Bericht selbst stehen:

1. **Konvergenz:** Die Lernkurve schwankt nach 500 Episoden noch (7,6 → 9,7 → 7,0 s). Die Q-Tabellen sind ein Schnappschuss, kein eingeschwungener Endstand.
2. **Faustregel:** Der Agent ist im Mittel so gut wie die Faustregel, nicht besser. Offen ist, ob das an zu kurzem Training oder an der groben Zustandskodierung (7 Klassen je Achse) liegt.
3. **Fairness:** In der Rushhour lässt der Agent die Nebenstrasse im schlechtesten Fall 68 s warten (Tagesplan 23 s, Faustregel 31 s). Die Belohnung kennt nur die Summe der Wartenden, nicht wie lange einzelne Autos warten.

Jede Variante unten zielt auf genau eine dieser Fragen und knüpft an einen Vorlesungsteil an.

## 2. Was gleich bleibt (für alle Varianten)

- Simulation, feste Regeln (Mindestgrün 5 s, Räumung 3 s, Maximalgrün 60 s, Wartezeit-Schutz 90 s, Anfahrverlust 2 s), Szenarien und Jitter (±15 %) wie in Lauf 1.
- Feste Pläne: `models/plans.json` aus Lauf 1, **nicht** neu eingestellt.
- Seeds: Trainingsläufe 1–5, Trainings-Episoden aus 1 000 000–1 999 999, Lernkurve auf den Validierungs-Seeds 1000–1002, Auswertung auf den **Test-Seeds 2000–2049**. Test-Seeds werden nie zum Einstellen oder Trainieren verwendet.
- Ausgewertet wird immer der **Stand nach der letzten Episode** (kein Auswählen des besten Zwischenstands).
- Demo-Lauf je Variante nach der Median-Regel aus Lauf 1 (Verbesserung in `rushhour_ns`), nicht der beste Lauf.
- Verglichen wird auf denselben Autos (gleicher Seed) gegen: Tagesplan (Baseline), bester Plan je Szenario, Faustregel und die fünf Agenten aus Lauf 1.

## 3. Varianten

| Kürzel | Was sich gegenüber Lauf 1 ändert | Vorlesungsbezug | Frage |
|---|---|---|---|
| **A** `lang` | 2000 statt 500 Episoden, ε fällt linear über die 2000 Episoden von 1,0 auf 0,05. Sonst identisch. | Woche 6/7: Konvergenz von Q-Learning, ε-greedy | 1 und 2 |
| **W** `wartezeit_sicht` | wie A, zusätzlich sieht der Agent die längste Wartezeit auf der roten Achse in 4 Klassen (0–14, 15–29, 30–44, 45+ s). Belohnung unverändert. | Woche 6: MDP, Markov-Eigenschaft des Zustands | Kontrollgruppe für F |
| **F2**, **F10** `fairness` | wie W, zusätzlich Fairness-Strafe in der Belohnung: je Sekunde −λ für jedes Fahrzeug, das länger als **T = 45 s** wartet; λ = 2 (F2) bzw. λ = 10 (F10). | Woche 1: Reward Engineering; Vortrag 28.10.: Reward Hacking | 3 |
| **D** `dqn` | Deep Q-Network statt Tabelle: kleines neuronales Netz (2 verdeckte Schichten à 64 Neuronen, ReLU) auf dem **ungerundeten** Zustand (Warteschlange je Zufahrt relativ zur Grünachse, Dauer der Grünphase, Räumung). Experience Replay (50 000 Übergänge, Minibatch 64), Target-Netz (Kopie alle 2000 Schritte), Huber-Verlust, Adam (Lernrate 5·10⁻⁴), γ = 0,98, ε linear von 1,0 auf 0,05 über die ersten 60 % der Episoden, 300 Episoden. Belohnung wie Lauf 1, für das Netz durch 10 geteilt. | Woche 9: DQN, Experience Replay, Target-Netz | 2 |

Bewusste Entscheidungen:

- **W vor F:** Ohne Wartezeit im Zustand könnte der Agent die Strafe nicht vorhersehen; die Belohnung hinge dann von etwas ab, das er nicht sieht (verletzt die Markov-Annahme aus Woche 6). W trennt den Effekt „sieht die Wartezeit“ vom Effekt „wird für lange Wartezeit bestraft“.
- **Zwei Werte für λ** statt eines: Das Ergebnis ist kein einzelner Punkt, sondern eine Abwägung („Preis der Fairness“). λ und T sind hier festgelegt und werden nicht nach dem Lauf angepasst.
- **D bekommt dieselbe Information wie die Tabelle**, nur ungerundet. So beantwortet D, ob die Rundung auf 7 Klassen Information kostet – nicht, ob mehr Information hilft.
- Gemessen und berichtet wird für alle Varianten die **Belohnung von Lauf 1** (mittlere Wartezeit) – auch für F, das auf eine andere Belohnung trainiert wurde.

## 4. Hypothesen und Erfolgskriterien

Jede Variante wird je Szenario über ihre fünf Trainingsläufe beurteilt. „Schlägt X“ heisst: **mindestens 4 von 5 Läufen** haben auf den 50 Test-Seeds eine tiefere mittlere Wartezeit als X.

| Nr. | Hypothese | Erfolgskriterium |
|---|---|---|
| H1 (A) | Längeres Training stabilisiert die Lernkurve. | Die Spanne der Greedy-Wartezeit über die letzten 25 % der Episoden (Mittel über die Läufe, max − min) ist in A kleiner als in Lauf 1. |
| H2 (A) | Längeres Training reicht, um die Faustregel zu schlagen. | A schlägt die Faustregel in beiden Rushhour-Szenarien. |
| H3 (F) | Die Fairness-Strafe senkt die längste Wartezeit auf der Nebenstrasse. | In beiden Rushhour-Szenarien ist die längste Wartezeit der Nebenstrasse (Maximum über Seeds, Mittel über die fünf Läufe) bei F10 tiefer als bei W. |
| H4 (F) | Fairness kostet wenig mittlere Wartezeit. | Bei F2 steigt die mittlere Wartezeit gegenüber W um höchstens 5 % (Mittel über die Läufe, je Rushhour-Szenario). F10 wird berichtet, ohne Schwelle. |
| H5 (D) | Ein DQN auf dem ungerundeten Zustand übertrifft die Tabelle. | D schlägt A und die Faustregel in beiden Rushhour-Szenarien. |

Wird eine Hypothese verfehlt, steht das so im Ergebnisbericht. Es wird nichts nachjustiert (weder Episoden, λ, T, Klassen noch Netzgrösse). Falls ein Lauf technisch scheitert (z. B. das Netz divergiert), wird das berichtet und nicht durch einen neuen Seed ersetzt.

## 5. Ablage

- Code: neue Module unter `src/smart_traffic/experiments/` und `src/smart_traffic/agents/dqn.py`; bestehende Befehle und Standardwerte bleiben unverändert (Tests aus Lauf 1 müssen grün bleiben).
- Modelle: `models_exp2/<variante>/run<SEED>/`
- Rohdaten: `outputs/exp2/` (nicht versioniert)
- Ergebnisse, Grafiken, Prüfung der Hypothesen: `docs/results_exp2/`
- Befehl: `smart-traffic-exp2 train` und `smart-traffic-exp2 evaluate`
