# Modell und Experimentplan

## Erste Simulationsversion

- Ein Zeitschritt entspricht einer Sekunde.
- Reihenfolge der Zufahrten: Nord, Süd, Ost, West.
- Pro Zufahrt kommt mit einer festgelegten Wahrscheinlichkeit ein Fahrzeug pro Sekunde an. Zufahrten sind im ersten Modell unabhängig.
- Pro grüner Zufahrt kann ein Fahrzeug pro Sekunde passieren; keine Abbieger, Fussgänger oder begrenzten Strassenkapazitäten.
- Aktionen: Grün beibehalten (0) oder Phasenwechsel anfordern (1).
- Ein Wechsel wird erst nach der Mindestgrünzeit (5 s) akzeptiert. Während der Gelb-/Räumungszeit (3 s) passieren keine Fahrzeuge.
- **Anfahrverlust:** In den ersten 2 Sekunden einer Grünphase fährt noch kein Fahrzeug ab. Das macht jeden Wechsel etwas teurer.
- **Maximalgrün:** Hat eine Achse seit 60 s Grün und wartet auf der anderen Achse mindestens ein Fahrzeug, leitet die Umgebung den Wechsel selbst ein.
- **Wartezeit-Schutz:** Wartet auf der roten Achse ein Fahrzeug seit 90 s, erzwingt die Umgebung den Wechsel, sobald das Mindestgrün erfüllt ist. Wartet das so lange auf der grünen Achse, wird ein Wechselwunsch ignoriert. Haben beide Achsen solche Fahrzeuge, hat die Achse mit der längsten Wartezeit Vorrang. Eingriffe gegen den Wunsch der Steuerung werden gezählt (`guard_interventions`): Jeder erzwungene Wechsel zählt einmal; ein abgelehnter Wechselwunsch zählt höchstens einmal je Grünphase, auch wenn die Steuerung ihn Sekunde für Sekunde wiederholt. So hängt die Zahl nicht davon ab, wie oft eine Steuerung nachfragt. Die Zählung ändert nichts daran, welche Wechsel stattfinden.
- Diese festen Regeln gelten für jede Steuerung, auch für den Agenten, und werden nicht gelernt. Die Werte stehen in `SimulationConfig`.
- Szenarien (`normal`, `rushhour_ns`, `rushhour_ow`) legen die Ankunftswahrscheinlichkeit je Zufahrt fest, optional abschnittsweise über die Zeit; sie liegen als JSON in `src/smart_traffic/scenarios/`. Eine Episode dauert 3600 simulierte Sekunden, die Umgebung hat die Schnittstelle `reset(seed)` / `step(action)`.

  Jede Szenario-Datei beschreibt `name`, `label`, `duration` (Sekunden) und `phases`: eine Liste von Abschnitten mit `until` (Sekunde, exklusiv) und `rates` (Ankunftswahrscheinlichkeit pro Sekunde für Nord, Süd, Ost, West). Geladen werden sie mit `load_scenarios()`.

  | Szenario | Nord/Süd | Ost/West | Zweck |
  |---|---|---|---|
  | `normal` | 0.13 | 0.13 | gleichmässiger Verkehr |
  | `rushhour_ns` | 0.33 | 0.09 | Morgenspitze auf der Nord–Süd-Achse |
  | `rushhour_ow` | 0.09 | 0.33 | Abendspitze auf der Ost–West-Achse |

- Reward: negative Anzahl der nach dem Schritt wartenden Fahrzeuge. Über alle Schritte ergibt das die negative kumulierte Wartezeit in Fahrzeugsekunden.
- Am Horizont noch wartende Fahrzeuge bleiben in der Auswertung sichtbar; ihre bisherige Wartezeit zählt mit.

## Lernzustand

Der Zustand ist relativ zur aktuellen Grünachse, damit der Agent „meine Seite / andere Seite“ lernt und beide Achsen dieselbe Tabelle nutzen: Warteschlange der grünen Achse (Summe beider Zufahrten) und der roten Achse, je in sieben Klassen (0, 1–2, 3–5, 6–9, 10–14, 15–24, 25+), dazu die Dauer der Grünphase in vier Klassen (vor Mindestgrün / kurz / mittel / lang) und ob gerade Räumung läuft. Die Zustandsdiskretisierung ist eine Approximation und kann Information verlieren; das ist beim Lesen der Ergebnisse zu bedenken.

Training: tabellarisches Q-Learning mit α = 0.1, γ = 0.98, ε linear von 1.0 auf 0.05, 500 Episoden pro Lauf, in jeder Episode ein zufälliges Szenario mit um ±15 % gestreuten Ankunftsraten.

## Evaluation

1. Auf getrennten Seeds trainieren, Parameter abstimmen und abschliessend testen: Trainingsepisoden ziehen ihre Seeds aus einem eigenen Bereich, die feste Ampel wird auf den Validierungs-Seeds 1000–1019 eingestellt, getestet wird auf den Test-Seeds 2000–2049.
2. Feste Grünzeiten auf Validierungsszenarien abstimmen: Rastersuche von Mindest- bis Maximalgrün, einmal als Tagesplan (Szenarien nach Tagesstunden gewichtet: 0.75 / 0.125 / 0.125) und einmal als bester Plan je Szenario.
3. Alle Steuerungen auf identischen Testankünften vergleichen: Tagesplan, bester Plan je Szenario, Faustregel (wechseln, wenn die eigene Seite leer ist und drüben jemand wartet) und der gelernte Agent.
4. Mehrere Trainingsläufe (Seeds 1–5) und Test-Seeds verwenden und Streuung berichten.
5. Gleichmässigen Verkehr und die asymmetrische Rushhour (Nord–Süd und Ost–West) untersuchen. Ein Szenario mit Richtungswechsel innerhalb einer Episode wurde bewusst nicht umgesetzt (siehe [roadmap.md](roadmap.md#bewusst-nicht-umgesetzt)).
6. Mittlere Wartezeit pro angekommenem Fahrzeug, Verbesserung und Gewinnquote gegenüber dem Tagesplan (je Seed gepaart), mittlere und längste Wartezeit je Richtung (Nord/Süd = Zufahrten Nord und Süd, Ost/West = Ost und West) und Eingriffe des Wartezeit-Schutzes berichten. Individuelle Wartezeiten werden pro Fahrzeug hochgezählt; noch wartende Fahrzeuge zählen mit. Die mittlere Wartezeit einer Richtung ist, wie die Gesamtkennzahl, die Summe der Wartezeiten aller auf dieser Achse angekommenen Fahrzeuge geteilt durch ihre Anzahl; die längste Wartezeit einer Richtung ist das Maximum über beide Zufahrten der Achse.

Die Befehle dazu stehen im [README](../README.md#training-und-auswertung), die Ergebnisse in [results/README.md](results/README.md).

## Entscheidungen und offene Punkte

Die frühere Liste offener Entscheidungen (Klassen, Maximalgrün, Wartezeit-Begrenzung, Trainingsumfang, Fairness-Kriterium) ist durch das Gesamtkonzept ersetzt: siehe die [Spec](spec.md), insbesondere Abschnitt 6 (technisches Design) und Abschnitt 8 (Erfolgskriterien). Alle Arbeitspakete sind erledigt (siehe [roadmap.md](roadmap.md)).

## Browseransicht und Messkonvention

`smart-traffic-ui` startet einen lokalen Python-HTTP-Server. Der Browser steuert die bestehende Python-Umgebung über JSON-Endpunkte; es gibt keine zweite Simulationsimplementierung in JavaScript. Start/Pause und Wiedergabegeschwindigkeit beeinflussen ausschliesslich den Aufrufzeitpunkt der Simulationsschritte. Ein Neustart setzt Zustand, Zufallszahlengenerator und Kennzahlen zurück.

In jedem Schritt entstehen zuerst die Ankünfte, danach erfolgen Freigaben, anschliessend wird die Wartezeit aller verbliebenen Fahrzeuge um eine Sekunde erhöht. Direkt durchfahrende Fahrzeuge haben damit null Wartesekunden. Die grafische Position ist eine interpolierte Darstellung des Warteschlangenmodells.

Die Signalanzeige beschreibt das zuletzt simulierte Sekundenintervall: Beim Wechsel eine Sekunde Gelb für die bisher grüne Achse, danach zwei Sekunden alle Rot. Während aller drei Intervalle gibt es keine Durchfahrten. Die Sicherheitsregel ist fest und wird nicht vom Agenten gelernt.

Aktuell werden keine Strassenkapazität und keine Fahrzeiten modelliert; der Anfahrverlust ist ein fester Wert von 2 Sekunden. Lange Warteschlangen können über den sichtbaren Ausschnitt hinausreichen; die Zahlen und Kennzahlen erfassen weiterhin alle Fahrzeuge.
