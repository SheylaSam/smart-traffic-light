# Experiment 2 – Ergebnisse und Prüfung der Hypothesen

Stand: 18.11.2026 · Grundlage: [Versuchsplan](../experiments/exp2-versuchsplan.md) (vor dem Rechnen festgelegt und seither unverändert) · Referenz: [Lauf 1](../results/README.md)

Alle Zahlen stammen unverändert aus dem Lauf `smart-traffic-exp2 train` und `smart-traffic-exp2 evaluate` mit den Standardwerten. Nichts wurde nach dem Lauf nachjustiert. Die vollständigen Tabellen stehen in [`summary.md`](summary.md), die Prüfung der Hypothesen maschinenlesbar in [`hypothesen.json`](hypothesen.json).

## Kurzfassung

- **Keine Variante schlägt die Faustregel klar.** Alle lernenden Ampeln landen in der Rushhour bei 6,8 bis 7,1 s mittlerer Wartezeit, die Faustregel bei 7,0 s, der Tagesplan bei 15,4 bis 15,6 s. Weder längeres Training (A), mehr Information (W), noch ein neuronales Netz auf dem ungerundeten Zustand (D) bringen den Agenten deutlich darüber hinaus. **Die Faustregel liegt in diesem Modell offenbar schon nahe am Optimum für die mittlere Wartezeit; der Agent findet sie selbst, kann sie aber kaum übertreffen.**
- **Länger trainieren hilft nicht – bei normalem Verkehr schadet es sogar.** Nach 2000 Episoden ist die Lernkurve kaum ruhiger als nach 500 (Spanne im letzten Viertel 4,6 statt 4,9 s), und bei normalem Verkehr ist A im Mittel schlechter als Lauf 1 (7,4 statt 6,6 s; ein Lauf mit 9,2 s sogar schlechter als der Tagesplan mit 8,8 s).
- **Die Fairness-Strafe hat das Gegenteil bewirkt.** Statt die längste Wartezeit der Nebenstrasse zu senken, hat sie sie erhöht (W 59 s → F10 70 bzw. 67 s, F2 64 bzw. 79 s). Die mittlere Wartezeit blieb gleich. Das ist ein Lehrbuchfall von Reward Engineering: Der Agent optimiert, was gemessen wird, nicht was gemeint ist. Warum genau, ist nicht geprüft (siehe Befund 2).
- **Das DQN funktioniert, ist aber nicht besser als die Tabelle.** Es erreicht dasselbe Niveau (6,9 s) mit der kleinsten Streuung zwischen den Läufen und schlägt die Faustregel in der Rushhour Ost–West in 5 von 5 Läufen, in Nord–Süd aber nur in 3 von 5. Ein Lauf lässt die Nebenstrasse bis 95 s warten, also bis an den Wartezeit-Schutz.

| Nr. | Hypothese | Ergebnis |
|---|---|---|
| H1 | Längeres Training stabilisiert die Lernkurve. | formal erfüllt (4,85 → 4,55 s Spanne), praktisch bedeutungslos |
| H2 | Längeres Training reicht, um die Faustregel zu schlagen. | **nicht erfüllt** (Nord–Süd 4 von 5, Ost–West 3 von 5 Läufen) |
| H3 | Die Fairness-Strafe senkt die längste Wartezeit der Nebenstrasse. | **nicht erfüllt, Gegenteil** (W 58,8 / 59,0 s → F10 69,6 / 67,0 s) |
| H4 | Fairness kostet wenig mittlere Wartezeit (F2 ≤ +5 % gegenüber W). | erfüllt (F2 sogar −1,8 / −1,6 %), aber ohne Fairness-Gewinn |
| H5 | Ein DQN übertrifft Tabelle und Faustregel. | **nicht erfüllt** (gegen A: 2 bzw. 3 von 5; gegen Faustregel: 3 bzw. 5 von 5) |

![Mittlere Wartezeit je Variante](wartezeit_varianten.png)

## Was gerechnet wurde

| Baustein | Wert |
|---|---|
| Varianten | A (2000 Episoden), W (+ längste Wartezeit der roten Achse im Zustand), F2 und F10 (+ Strafe −λ je Fahrzeug und Sekunde über 45 s), D (Deep Q-Network, 300 Episoden) |
| Trainingsläufe | je Variante 5 (Seeds 1–5), ausgewertet der Stand nach der letzten Episode |
| Vergleich | Tagesplan, bester Plan je Szenario, Faustregel und die 5 Agenten aus Lauf 1, alle auf denselben Autos |
| Auswertung | Test-Seeds 2000–2049, 3 Szenarien, 33 Steuerungen, 4950 Episoden |
| Laufzeit | Training aller Varianten rund 45 min (Cloud-Container, 2 Kerne), Auswertung 3 min |

**Lauf 1 ist unberührt.** Die Ergänzungen im Code haben Standardwerte, mit denen `smart-traffic train` die Q-Tabellen und Lernkurven von Lauf 1 byte-identisch erzeugt (alle fünf Läufe mit `cmp` geprüft). Die 146 Tests aus Lauf 1 und 9 neue Tests (`tests/test_exp2.py`, darunter eine numerische Gradientenprüfung des DQN) sind grün. Die Trainingsläufe sind deterministisch: F10 Lauf 1 wurde zweimal trainiert und war byte-identisch.

## Befund 1: Länger trainieren ist nicht die Lösung

![Lernkurven](lernkurven_exp2.png)

Die Lernkurve von A sinkt wie in Lauf 1 nach rund 100 Episoden unter den Tagesplan und pendelt danach zwischen etwa 7 und 10 s – auch nach 1000 und 1500 Episoden. Erst am Ende liegt sie wieder bei 7 s. Mehr Episoden machen das Pendeln nicht kleiner.

Bei normalem Verkehr ist A sogar schlechter als Lauf 1: im Mittel 7,40 statt 6,61 s, und die Läufe streuen von 6,71 bis 9,17 s. Lauf 1 von A ist bei normalem Verkehr schlechter als der Tagesplan.

**Einordnung (nicht getestet):** Q-Learning mit fester Lernrate α = 0,1 in einer zufälligen Umgebung konvergiert nicht auf feste Werte; jede Episode verschiebt die Q-Werte wieder ein Stück. Die gespeicherte Tabelle ist dann immer ein Schnappschuss der letzten Episoden, egal wie lange man trainiert. Weil zwei Drittel der Trainingsepisoden Rushhour sind, kann dieser Schnappschuss zufällig auf Rushhour zugeschnitten sein und bei normalem Verkehr schlechter entscheiden. Der übliche Ausweg wäre eine **abnehmende Lernrate** (die Konvergenzbedingung von Q-Learning verlangt, dass die Lernrate gegen null geht) oder die Auswahl des Zwischenstands auf den Validierungs-Seeds. Beides ist nicht Teil dieses Experiments.

## Befund 2: Die Fairness-Strafe bestraft das Falsche

![Preis der Fairness](preis_der_fairness.png)

In der Rushhour Nord–Süd (Nebenstrasse Ost/West):

| Steuerung | Mittlere Wartezeit (s) | Längste Wartezeit Nebenstrasse (s) | Ø Wartezeit Nebenstrasse (s) | Ø Wartezeit Hauptachse (s) |
|---|---|---|---|---|
| Faustregel | 7,01 | 31 | 9,1 | 6,4 |
| W (sieht Wartezeit, keine Strafe) | 6,88 | 59 | 12,2 | 5,5 |
| F2 (λ = 2) | 6,75 | 64 | 10,8 | 5,7 |
| F10 (λ = 10) | 7,04 | 70 | 11,5 | 5,8 |

(Varianten: Mittel über 5 Läufe. Rushhour Ost–West spiegelbildlich, siehe [`summary.md`](summary.md).)

Warum das so ist, zeigen diese Zahlen nicht eindeutig. Auf den Test-Seeds wartet auf der Hauptachse bei F10 niemand länger als 25–29 s; die Strafe ab 45 s trifft dort also fast nur Autos der Nebenstrasse. Ausserdem streuen die fünf Läufe stark (längste Wartezeit Nebenstrasse: W 43–82 s, F10 60–80 s). Eine **Vermutung**: Im Training, mit Zufallsaktionen und gestreuter Nachfrage, bilden sich auf der Hauptachse lange Schlangen, in denen viele Fahrzeuge gleichzeitig die 45 s überschreiten. Weil die Strafe Fahrzeuge zählt, lernt der Agent, das zu vermeiden, und lässt dafür einzelne Autos auf der Nebenstrasse länger warten. Geprüft ist das nicht; dafür müsste man zählen, wo die Strafe im Training anfällt.

Gleichzeitig zeigt die Faustregel, dass es keinen echten Zielkonflikt gibt: Sie erreicht dieselbe mittlere Wartezeit (7,0 s) mit einer längsten Nebenstrassen-Wartezeit von 31 s. **Fairness war hier nicht teuer – sie war nur schlecht in die Belohnung übersetzt.**

**Folgerung für die Präsentation (Kapitel 4, Grenzen & Ethik):** Das stützt die Haltung der Spec, Fairness als **feste Regel** (Wartezeit-Schutz) vorzugeben statt sie dem Agenten über die Belohnung beizubringen: „Die KI optimiert, die Grenzen setzt der Mensch.“ Und es ist ein konkretes Beispiel für die Warnung aus der Vorlesung: Ein Agent optimiert, was man misst, nicht was man meint.

Eine Strafe auf die **längste** Wartezeit je Achse (statt auf die Anzahl Fahrzeuge) würde dieses Problem vermutlich vermeiden. Das ist eine neue Hypothese, die nach diesem Ergebnis entstanden ist; sie ist hier nicht getestet.

## Befund 3: Das neuronale Netz hebt die Decke nicht

Das DQN (Variante D) bekommt dieselbe Information wie die Tabelle, aber ungerundet: die Warteschlange jeder Zufahrt statt 7 Klassen je Achse. Es erreicht in der Rushhour 6,89 bzw. 6,88 s, die Tabelle mit 2000 Episoden (A) 6,93 bzw. 6,97 s – praktisch gleich. Auffällig ist die kleinere Streuung zwischen den Läufen (Nord–Süd 6,68 bis 7,09 s, bei A 6,48 bis 7,73 s) und dass D die Faustregel in der Rushhour Ost–West in allen 5 Läufen schlägt. Bei normalem Verkehr ist D die beste der neuen Varianten (6,68 s), liegt aber knapp hinter Lauf 1 (6,61 s) und der Faustregel (6,49 s).

Die Rundung auf Klassen ist also **nicht** der Engpass. Die Grenze liegt eher im Problem selbst: Mit nur zwei Aktionen (halten/wechseln) und Warteschlangen als Information gibt es wenig, was über „wechseln, wenn die eigene Seite leer ist“ hinausgeht.

Bei der Fairness schneidet D nicht besser ab: Lauf 4 lässt die Nebenstrasse in zwei Test-Episoden bis 95 s warten; in einer davon musste der Wartezeit-Schutz eingreifen. Alle anderen Varianten lösen den Schutz auf den Test-Seeds höchstens einmal in 50 Episoden aus (F2 Lauf 2, Rushhour Ost–West).

## Was das für das Projekt heisst

1. **Die Kernaussage von Lauf 1 bleibt und wird stärker:** Der Agent lernt ohne Vorwissen eine Strategie auf dem Niveau der verkehrsabhängigen Faustregel und halbiert die Wartezeit gegenüber dem Tagesplan. Das gilt für jede getestete Variante, also ist es kein Zufall eines Laufs.
2. **Die ehrliche Grenze ist jetzt belegt statt vermutet:** Weder mehr Training noch ein neuronales Netz bringen den Agenten über die Faustregel hinaus. In diesem vereinfachten Modell ist die Faustregel nahe am Optimum für die mittlere Wartezeit.
3. **Der Ethik-Teil bekommt ein echtes Experiment:** Fairness über die Belohnung zu erzwingen ging schief; Fairness als feste Regel funktioniert. Das ist eine Aussage, die man in der Präsentation mit einer Grafik zeigen kann ([`preis_der_fairness.png`](preis_der_fairness.png)).

## Grenzen

- Fünf Trainingsläufe je Variante sind wenig; die Unterschiede zwischen den Varianten (0,1 bis 0,2 s) sind kleiner als die Streuung zwischen den Läufen einer Variante.
- λ, T, Episodenzahlen und Netzgrösse sind je ein festgelegter Punkt, keine Suche. Eine andere Wahl könnte andere Ergebnisse liefern; das wurde bewusst nicht ausprobiert.
- Die Erklärungen in den Befunden 1 und 2 sind Deutungen der Zahlen, keine getesteten Hypothesen.
- Gleiches Modell wie Lauf 1: eine Kreuzung, keine Abbieger, Fussgänger oder Fahrphysik.

## Dateien und Neuerzeugung

| Datei | Inhalt |
|---|---|
| [`summary.md`](summary.md) | alle Steuerungen und Varianten je Szenario, mit Spanne über die Läufe |
| [`hypothesen.json`](hypothesen.json) | automatische Prüfung H1–H5 |
| [`wartezeit_varianten.png`](wartezeit_varianten.png) | mittlere Wartezeit je Variante und Szenario |
| [`preis_der_fairness.png`](preis_der_fairness.png) | mittlere gegen längste Wartezeit der Nebenstrasse |
| [`lernkurven_exp2.png`](lernkurven_exp2.png) | Lernkurven Lauf 1, A und D |
| `../../models_exp2/<Variante>/run<SEED>/` | Q-Tabellen bzw. Netzgewichte (`q_ep<N>.json`) und Lernkurven |

```bash
python -m pip install -e ".[analysis]"
smart-traffic-exp2 train      # rund 45 min auf 2 Kernen
smart-traffic-exp2 evaluate   # rund 3 min
```
