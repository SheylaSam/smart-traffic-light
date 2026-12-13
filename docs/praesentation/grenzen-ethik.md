# Grenzen & Ethik

Platz im Ablauf: Spec 4, Punkt 8, direkt nach Kapitel 4 (Fairness & Ergebnis). Zwei Folien für das Video, darunter ein längerer Text für den Bericht.

## Folie 1: Wer zahlt für die gesparte Zeit?

**Die Hauptstrasse gewinnt, die Nebenstrasse zahlt.**

Rushhour Nord–Süd, 50 Test-Stunden, gleiche Autos für beide Ampeln:

| | Tagesplan | Lernende Ampel |
|---|---|---|
| Ø Wartezeit Hauptachse | 17,6 s | 6,3 s |
| Ø Wartezeit Nebenstrasse | 8,4 s | 9,4 s |
| Längste Wartezeit Nebenstrasse | 23 s | 68 s |

Im Durchschnitt halbiert die Ampel die Wartezeit. Einzelne Autos auf der Nebenstrasse warten dafür fast dreimal so lang wie heute.

**Sprechtext (ca. 30 s):** Die lernende Ampel optimiert genau das, was wir ihr als Belohnung gegeben haben: möglichst wenige wartende Autos. Das erreicht sie am einfachsten, indem sie die volle Hauptachse bevorzugt. Wer auf der Nebenstrasse steht, wartet im Schnitt eine Sekunde länger als heute, im schlechtesten Fall 68 statt 23 Sekunden. Die Durchschnittszahl verschweigt das. Deshalb zeigen wir immer auch die längste Wartezeit je Richtung.

## Folie 2: Die KI optimiert, die Grenzen setzt der Mensch

**Fairness lässt sich schlecht belohnen, aber gut vorschreiben.**

- Versuch: Strafe für jedes Auto, das länger als 45 s wartet. Ergebnis: Die längste Wartezeit der Nebenstrasse stieg von 59 s auf 70 s.
- Was funktioniert: eine feste Regel. Nach 90 s muss die Ampel wechseln. Der trainierte Agent hat sie auf den Test-Seeds nie gebraucht.
- Dass es auch fair geht, zeigt die einfache Faustregel: gleiche Ø Wartezeit (7,0 s), längste Wartezeit Nebenstrasse nur 31 s.

**Sprechtext (ca. 40 s):** Wir wollten die Ampel fairer machen und haben ihr eine Strafe für lange Wartezeiten in die Belohnung geschrieben. Das Gegenteil ist passiert: Die Nebenstrasse wartete danach noch länger. Ein klassischer Fall aus der Vorlesung: Ein Agent optimiert, was man misst, nicht was man meint. Funktioniert hat dagegen eine feste Regel, die der Mensch vorgibt: Nach 90 Sekunden wird gewechselt, egal was der Agent will. Für uns ist das die wichtigste Lehre: Die KI optimiert, die Grenzen setzt der Mensch.

## Text für den Bericht

### Grenzen des Modells

Unsere Ergebnisse gelten für ein bewusst einfaches Modell: eine einzelne Kreuzung mit vier Zufahrten, ohne Abbieger, Fussgänger, Velos, Busse oder Blaulichtfahrzeuge. Autos kommen zufällig an und fahren nach einer festen Anfahrzeit ab; Fahrphysik, Rückstau aus Nachbarkreuzungen und Grüne Wellen gibt es nicht. Getestet haben wir drei Szenarien mit gleichbleibender Nachfrage. Wie die Ampel reagiert, wenn sich der Verkehr innerhalb einer Stunde ändert oder ein Unfall eine Zufahrt blockiert, wissen wir nicht.

Auch die Zahlen haben Grenzen. Gegenüber dem Tagesplan spart die lernende Ampel in der Rushhour gut die Hälfte der Wartezeit. Gegenüber einem festen Plan, der auf das jeweilige Szenario abgestimmt ist, bleiben nur noch 3 bis 9 Prozentpunkte. Eine einfache verkehrsabhängige Faustregel («wechseln, wenn die eigene Seite leer ist und drüben jemand wartet») ist ungefähr gleich gut. Der Agent hat diese Strategie selbst gefunden, aber nicht übertroffen; weder mehr Training noch ein neuronales Netz haben daran etwas geändert (Experiment 2). Für eine echte Kreuzung wäre deshalb zuerst zu prüfen, ob eine bewährte verkehrsabhängige Steuerung nicht schon reicht.

### Fairness

Die Belohnung zählt wartende Autos. Damit ist ein Auto auf der Hauptachse gleich viel wert wie eines auf der Nebenstrasse, aber auf der Hauptachse stehen in der Rushhour viel mehr. Der Agent bevorzugt sie deshalb: Dort sinkt die mittlere Wartezeit von 17,6 auf 6,3 s, auf der Nebenstrasse steigt sie von 8,4 auf 9,4 s, und die längste Wartezeit eines einzelnen Autos steigt dort von 23 auf 68 s (Rushhour Nord–Süd, Demo-Agent, 50 Test-Seeds). Wer eine solche Ampel einsetzt, entscheidet also mit, wer warten muss. In einer Stadt könnte die Nebenstrasse eine Wohnstrasse mit Schulweg sein.

Unser Versuch, Fairness über die Belohnung zu erzwingen, ist gescheitert: Mit einer Strafe für jedes Auto über 45 s Wartezeit stieg die längste Wartezeit der Nebenstrasse von 59 s auf 70 s. Warum genau, haben wir nicht geprüft. Gewirkt hat dagegen der feste Wartezeit-Schutz: Nach 90 s muss die Ampel wechseln, unabhängig vom Agenten. Zusammen mit Mindestgrün und Räumungszeit gehört er zu den Regeln, die nicht gelernt werden. Das halten wir für den richtigen Weg: Sicherheit und Mindestfairness gibt der Mensch fest vor, innerhalb dieser Grenzen darf die KI optimieren.

### Was eine echte Stadt bedenken müsste

- **Wer haftet?** Eine Ampel ist sicherheitskritisch. Die festen Regeln (Mindestgrün, Räumung, Wartezeit-Schutz) müssen unabhängig vom gelernten Teil geprüft und abgenommen werden.
- **Nachvollziehbarkeit:** Eine Q-Tabelle mit 275 Zeilen (so viele der 392 möglichen Zustände hat der Demo-Agent kennengelernt) kann man vollständig ansehen und erklären (Q·CORE zeigt das). Ein neuronales Netz könnte man nicht so prüfen, obwohl es in unserem Test gleich gut war.
- **Was wird gemessen?** Unsere Belohnung kennt nur Autos. Fussgänger, Velos, Bus-Pünktlichkeit, Lärm und Abgase in Wohnstrassen müssten bewusst mitgewichtet werden, sonst optimiert die Ampel sie weg.
- **Daten:** Eine echte Ampel bräuchte Sensoren oder Kameras, um Warteschlangen zu zählen. Kameras werfen Datenschutzfragen auf; Induktionsschleifen zählen Fahrzeuge, ohne Personen zu erfassen.
- **Ausprobieren im Betrieb:** Ein Agent lernt durch Ausprobieren. Auf einer echten Kreuzung darf er das nicht. Training gehört in die Simulation, auf der Strasse läuft nur die fertige, geprüfte Tabelle.

Quellen der Zahlen: [Lauf 1](../results/README.md) und [`summary.md`](../results/summary.md), [Experiment 2](../results_exp2/README.md), Befund 2.
