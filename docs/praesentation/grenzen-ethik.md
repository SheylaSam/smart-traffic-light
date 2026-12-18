# Grenzen & Ethik

Text für den Bericht. Auf den Folien steht die Kurzfassung (Folien 11 und 12).

## Grenzen des Modells

Unsere Ergebnisse gelten für ein bewusst einfaches Modell: eine einzelne Kreuzung mit vier Zufahrten, ohne Abbieger, Fussgänger, Velos, Busse oder Blaulichtfahrzeuge. Autos kommen zufällig an und fahren nach einer festen Anfahrzeit ab; Fahrphysik, Rückstau aus Nachbarkreuzungen und Grüne Wellen gibt es nicht. Getestet haben wir drei Szenarien mit gleichbleibender Nachfrage. Wie die Ampel reagiert, wenn sich der Verkehr innerhalb einer Stunde ändert oder ein Unfall eine Zufahrt blockiert, wissen wir nicht.

Auch die Zahlen haben Grenzen. Gegenüber dem Tagesplan spart die lernende Ampel in der Rushhour gut die Hälfte der Wartezeit. Gegenüber einem festen Plan, der auf das jeweilige Szenario abgestimmt ist, bleiben nur noch 3 bis 9 Prozentpunkte. Eine einfache verkehrsabhängige Faustregel («wechseln, wenn die eigene Seite leer ist und drüben jemand wartet») ist ungefähr gleich gut. Der Agent hat diese Strategie selbst gefunden, aber nicht übertroffen; weder mehr Training noch ein neuronales Netz haben daran etwas geändert (Experiment 2). Für eine echte Kreuzung wäre deshalb zuerst zu prüfen, ob eine bewährte verkehrsabhängige Steuerung nicht schon reicht.

## Fairness

Die Belohnung zählt wartende Autos. Damit ist ein Auto auf der Hauptachse gleich viel wert wie eines auf der Nebenstrasse, aber auf der Hauptachse stehen in der Rushhour viel mehr. Der Agent bevorzugt sie deshalb: Dort sinkt die mittlere Wartezeit von 17,6 auf 6,3 s, auf der Nebenstrasse steigt sie von 8,4 auf 9,4 s, und die längste Wartezeit eines einzelnen Autos steigt dort von 23 auf 68 s (Rushhour Nord–Süd, Demo-Agent, 50 Test-Seeds). Wer eine solche Ampel einsetzt, entscheidet also mit, wer warten muss. In einer Stadt könnte die Nebenstrasse eine Wohnstrasse mit Schulweg sein.

Unser Versuch, Fairness über die Belohnung zu erzwingen, ist gescheitert: Mit einer Strafe für jedes Auto über 45 s Wartezeit stieg die längste Wartezeit der Nebenstrasse von 59 s auf 70 s. Warum genau, haben wir nicht geprüft. Gewirkt hat dagegen der feste Wartezeit-Schutz: Nach 90 s muss die Ampel wechseln, unabhängig vom Agenten. Zusammen mit Mindestgrün und Räumungszeit gehört er zu den Regeln, die nicht gelernt werden. Das halten wir für den richtigen Weg: Sicherheit und Mindestfairness gibt der Mensch fest vor, innerhalb dieser Grenzen darf die KI optimieren.

## Was eine echte Stadt bedenken müsste

- **Wer haftet?** Eine Ampel ist sicherheitskritisch. Die festen Regeln (Mindestgrün, Räumung, Wartezeit-Schutz) müssen unabhängig vom gelernten Teil geprüft und abgenommen werden.
- **Nachvollziehbarkeit:** Eine Q-Tabelle mit 275 Zeilen (so viele der 392 möglichen Zustände hat der Demo-Agent kennengelernt) kann man vollständig ansehen und erklären (Q·CORE zeigt das). Ein neuronales Netz könnte man nicht so prüfen, obwohl es in unserem Test gleich gut war.
- **Was wird gemessen?** Unsere Belohnung kennt nur Autos. Fussgänger, Velos, Bus-Pünktlichkeit, Lärm und Abgase in Wohnstrassen müssten bewusst mitgewichtet werden, sonst optimiert die Ampel sie weg.
- **Daten:** Eine echte Ampel bräuchte Sensoren oder Kameras, um Warteschlangen zu zählen. Kameras werfen Datenschutzfragen auf; Induktionsschleifen zählen Fahrzeuge, ohne Personen zu erfassen.
- **Ausprobieren im Betrieb:** Ein Agent lernt durch Ausprobieren. Auf einer echten Kreuzung darf er das nicht. Training gehört in die Simulation, auf der Strasse läuft nur die fertige, geprüfte Tabelle.

Quellen der Zahlen: [Lauf 1](../results/README.md) und [`summary.md`](../results/summary.md), [Experiment 2](../results_exp2/README.md), Befund 2.
