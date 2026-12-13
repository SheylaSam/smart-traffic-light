# Folie: Was aus dem Kurs steckt in der Ampel?

Platz im Ablauf: nach «Methode» (Spec 4, Punkt 3) oder als Zusammenfassung vor dem Fazit.

## Folie

**Aus dem Kurs in die Kreuzung**

| Kurs | In unserer Ampel |
|---|---|
| Agent, Umgebung, Belohnung (W1) | Ampel entscheidet jede Sekunde: Grün halten oder wechseln. Belohnung: minus wartende Autos |
| MDP, Markov-Eigenschaft (W3, W10) | Zustand: Schlange grün / rot, Grün-Dauer, Räumung → 392 Zustände |
| Diskontfaktor γ (W1) | γ = 0,98: Ein Schritt ist eine Sekunde, der Agent muss weit vorausschauen |
| ε-greedy (W4, W6) | ε sinkt im Training von 100 % auf 5 % Zufall |
| Q-Learning, TD-Update (W6, W7) | Q-Tabelle, 500 Trainingsstunden, 5 Läufe mit verschiedenen Seeds |
| Reward Engineering (W1) | Fairness-Strafe ging nach hinten los → Fairness als feste Regel |
| Deep Q-Learning (W9) | Vergleich mit DQN: gleich gut wie die Tabelle, nicht besser |
| «Wann RL?» (W10) | Folge von Entscheidungen, langfristiges Ziel, Lösung nicht vorgegeben |

## Sprechtext (ca. 40 s)

Die Ampel ist ein Lehrbuch-Agent aus Woche 1: Sie sieht die Kreuzung, entscheidet jede Sekunde «halten» oder «wechseln» und bekommt als Belohnung minus die Zahl der wartenden Autos. Den Zustand haben wir als MDP in Klassen gerundet, so passt alles in eine Tabelle mit höchstens 392 Zeilen. Gelernt wird mit Q-Learning, genau mit dem Update aus Woche 6, und mit ε-greedy: Am Anfang probiert die Ampel fast nur aus, am Schluss nur noch in 5 % der Fälle. Zwei Kursthemen haben wir zusätzlich ausprobiert: Reward Engineering, als wir Fairness über die Belohnung erzwingen wollten, und Deep Q-Learning als Vergleich.

## Falls jemand nachfragt

- **Warum nicht Value Iteration (W3, W6, W7)?** Value Iteration braucht die Übergangswahrscheinlichkeiten. Bei zufällig ankommenden Autos kennt sie niemand in geschlossener Form. Q-Learning lernt ohne dieses Modell, nur aus Erfahrung.
- **Warum nicht Monte Carlo (W4, W6)?** Monte Carlo lernt erst am Ende einer Episode, hier also nach einer Stunde Verkehr. TD lernt nach jeder Sekunde.
- **Ist der Zustand wirklich Markov (W10)?** Nicht ganz: Die Ampel sieht nicht, wie lange ein Auto schon wartet. Genau das haben wir in Experiment 2 nachgerüstet (Variante W). Die mittlere Wartezeit hat sich dadurch nicht verbessert.
- **Modellbasiertes Lernen, Planung (W11)?** Unser Simulator wäre so ein Modell. Planung damit ist ein möglicher nächster Schritt, nicht umgesetzt.
- **REINFORCE, Actor-Critic, PPO (W9, W12)?** Bei zwei Aktionen und 392 Zuständen bringt das nichts, was die Tabelle nicht schon kann; das DQN hat das bestätigt. Ausblick, nicht umgesetzt.

Quellen der Zahlen: `src/smart_traffic/training/loop.py` (α, γ, ε), `src/smart_traffic/agents/state.py` (7 × 7 × 4 × 2 Zustände), [Experiment 2](../results_exp2/README.md).
