# Lernende Ampel – Design

Stand: 31.10.2026 · Autorin: Sheyla (mit Claude) · Projektpartner: Andrea (`don69andrea`)

> Dies ist das Konzept vom 31.10.2026, vor der Umsetzung. Einzelne Pfade und Namen haben sich beim Bauen geändert (z. B. liegen die Szenarien in `src/smart_traffic/scenarios/`); die aktuelle Struktur steht im [README](../README.md#struktur), was bewusst weggelassen wurde in der [Roadmap](roadmap.md#bewusst-nicht-umgesetzt).

Dieses Dokument beschreibt, was bis zur Präsentation im Dezember gebaut wird und warum. Es ergänzt [docs/design.md](design.md) (Modellannahmen der ersten Simulationsversion) und ersetzt dort die Liste „Offene Entscheidungen“. Entscheidungen sind mit ihrer Herkunft markiert: **[Sheyla]** wurde mit Sheyla abgesprochen, **[Claude]** ist eine Annahme von Claude, die Sheyla beim Lesen prüfen kann.

## 1. Zweck

Semesterprojekt im Modul Reinforcement Learning (FHNW, Prof. Renold). Leistungsnachweis ist ein Gruppenprojekt mit Konzeption, prototypischer Umsetzung und Dokumentation, bewertet nach **Originalität, Machbarkeit und Präsentation**.

Der Pitch: Eine intelligente Ampel lernt mit Q-Learning, Staus und Wartezeiten zu reduzieren. Ein Agent entscheidet an einer einzelnen Kreuzung anhand der Warteschlangen, ob er die Grünphase verlängert oder die Richtung wechselt. Mindestgrünzeiten und sichere Phasenwechsel sind fest vorgegeben. Verglichen wird mit einer klassischen Ampel mit festen Schaltzeiten, bei normalem Verkehr und in der Rushhour. In der Präsentation laufen beide Varianten sichtbar nebeneinander.

Das Projekt soll direkt zeigen, was im Kurs behandelt wurde: MDP (Zustand, Aktion, Belohnung), Q-Learning mit Temporal-Difference-Update und ε-greedy-Exploration.

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Ein trainierter, tabellarischer Q-Learning-Agent, der die Wartezeit gegenüber einer realistisch eingestellten festen Ampel messbar senkt, vor allem in der Rushhour.
- Ein ehrlicher, reproduzierbarer Vergleich über viele Testläufe, mit Streuung.
- Eine Präsentation, die als geführte Geschichte in vier Kapiteln funktioniert, mit einem Widget, das beide Ampeln nebeneinander abspielt.
- Ein Repository, in das Andrea jederzeit einsteigen kann: klare Aufgaben, Tests, CI.

**Nicht-Ziele**
- Mehrere Kreuzungen, Abbieger, Fussgänger, Fahrphysik, SUMO.
- Deep RL (DQN, PPO). Höchstens als Ausblick in der Präsentation. **Ausnahme (Entscheid 13.12.2026):** Experiment 2 vergleicht als Variante D ein kleines DQN mit der Tabelle ([Versuchsplan](experiments/exp2-versuchsplan.md)). Die Hauptauswertung bleibt Lauf 1 mit tabellarischem Q-Learning.
- Eine zweite Simulation in JavaScript. Gerechnet wird ausschliesslich in Python. **Ausnahme (Entscheid 13.12.2026):** Q·CORE (`docs/widget/q-core.html`) enthält eine Zeile-für-Zeile-Kopie des Simulationskerns in JavaScript, damit man das Lernen im Browser zeigen kann. Alle Zahlen in `docs/results/` kommen weiter aus Python; dass die Kopie gleich rechnet, prüft `scripts/verify_qcore.py` in der CI.

**Anti-Ziele** (wäre ein Misserfolg, auch wenn es technisch läuft)
- Ein Ergebnis, das nach Rosinenpickerei aussieht: ein einzelner günstiger Lauf oder eine absichtlich schlecht eingestellte feste Ampel.
- Eine KI, die eine Richtung unbemerkt verhungern lässt.
- Eine Präsentation, die an einer einzigen fragilen Stelle hängt (Internet, lokaler Server) ohne Ausweichmöglichkeit.

## 3. Rahmenbedingungen

- **Termin [Sheyla]:** Präsentation im Dezember 2026, genaues Datum offen. Rund sechs Wochen Arbeitszeit ab Anfang November.
- **Repo [Sheyla]:** Weiterarbeit im bestehenden `SheylaSam/smart-traffic-light` (privat). Python ≥ 3.10.
- **Feste Regeln [Sheyla]:** Mindestgrünzeit und sichere Phasenwechsel (Gelb/Räumung) sind nicht Teil des Lernens. Bestehende Werte: Mindestgrün 5 s, Räumung 3 s (1 s Gelb, 2 s alle Rot).
- **Abhängigkeiten [Claude]:** Der Simulations- und Lernkern bleibt ohne externe Bibliotheken. matplotlib kommt nur für Auswertungsgrafiken dazu (optionale Abhängigkeit, z. B. `pip install -e .[analysis]`).
- **Widget (technische Grenzen):** Ein Widget ist ein einzelnes HTML-Dokument in einem Sandbox-iframe, inline rund 750 × 422 px, als Vollbild oder in einer Folie bühnenfüllend (`data-bleed="contain"`). CDN-Skripte sind erlaubt, lokale Dateien nicht. Daten müssen eingebettet werden.

## 4. Die Präsentation [Sheyla]

Die Präsentation hat eine Folie pro Element. Die vier Kapitel bilden die Mitte; drumherum ([Claude], von Sheyla grob bestätigt):

1. Titel
2. Problem: „Warum warten wir an leeren Kreuzungen?“
3. Methode: Kreuzung als MDP (Zustand, Aktion, Belohnung), Q-Learning-Update aus der Vorlesung, ε-greedy
4. **Kapitel 1 – Normaler Verkehr [Sheyla, angepasst nach Prüfung]:** gleichmässiger Verkehr. Weil Autos zufällig kommen, gibt die feste Ampel schon hier immer wieder „Grün für niemanden“; die lernende Ampel ist bereits besser. Botschaft: „Schon bei normalem Verkehr besser, in der Rushhour noch deutlicher.“ (Eine Vorabschätzung mit einer einfachen Faustregel statt des Agenten ergab gegenüber dem Tagesplan grob ein Drittel weniger Wartezeit bei normalem Verkehr und etwa die Hälfte in der Rushhour. Die Präsentation nennt nur die gemessenen Zahlen des trainierten Agenten.)
5. **Kapitel 2 – Rushhour:** eine Achse voll; die feste Ampel gibt der leeren Querstrasse Grün, die lernende viel seltener. Die Wartezeit-Zähler laufen deutlich auseinander, am Ende eine greifbare Zahl.
6. **Kapitel 3 – Die Ampel lernt:** derselbe Rushhour-Verkehr mit dem Agenten nach wenig, mittel und viel Training (Richtwert 0 / 50 / 500 Episoden) gegen die feste Ampel, dazu die Lernkurve. Untrainiert ist der Agent schlechter, das ist gewollt; hier sieht man auch, wie oft die Schutzregel (6.1) eingreifen muss.
7. **Kapitel 4 – Fairness & Ergebnis [Sheyla]:** längste Wartezeit je Richtung für beide Ampeln und wie oft die Schutzregel eingreifen musste (beim trainierten Agenten idealerweise nie). Botschaft für den Ethik-Teil: Die KI optimiert, die Grenzen setzt der Mensch. Dazu das Gesamtergebnis über alle Testläufe statt nur über den Demo-Lauf, die Gegenprobe gegen den besten festen Plan je Szenario und als Pointe die verkehrsabhängige Faustregel (6.5): Die lernende Ampel findet von selbst eine Strategie, die Verkehrsingenieure kennen, ohne dass man sie ihr erklärt.
8. Grenzen & Ethik: was das Modell nicht abbildet, was eine echte Stadt bedenken müsste.
9. Fazit & Ausblick.

Grundprinzip in allen Kapiteln: **Beide Ampeln bekommen exakt dieselben Autos** (gleicher Seed, identische Ankünfte).

In jedem Kapitel-Element sitzt das Widget mit dem passenden Lauf. Es zeigt das Duell wie im Entwurf „Variante C“: zwei Kreuzungen nebeneinander, darüber ein Satz, worauf man achten soll, darunter je ein Wartezeit-Zähler und der Unterschied in Prozent. Bedienung: Play/Pause, Tempo, Neustart, „Details einblenden“ (Wartezeit-Kurve, längste Wartezeit je Richtung, live die Q-Werte „halten“/„wechseln“ und die gewählte Aktion).

Die bestehende lokale Browseransicht bleibt als Entwicklungswerkzeug und als Rückfallebene ohne Internet.

## 5. Zusammenarbeit [Sheyla]

Sheyla legt los, Andrea steigt in Schüben ein. Deshalb ([Claude]):
- Aufgaben stehen als **GitHub Issues** im Repo mit einem Projekt-Board (Backlog / In Arbeit / Erledigt). Sie werden aus dem Umsetzungsplan erzeugt.
- Jede Aufgabe ist für sich allein machbar; geeignete sind mit dem Label `guter Einstieg` markiert.
- Arbeit auf Branches mit Pull Requests (wie im README). CI muss grün sein, damit sporadische Beiträge nichts unbemerkt kaputt machen.

## 6. Technisches Design [Claude]

### 6.1 Umgebung

- Die `Intersection` bekommt eine Schnittstelle nach dem Muster der Gym-Übung im Kurs, ohne `gymnasium` als Abhängigkeit: `reset(seed) -> (observation, info)` und `step(action) -> (observation, reward, terminated, truncated, info)`. Eine Episode endet per Zeitlimit (`truncated`), nicht terminal.
- Ankünfte hängen nur von Szenario und Seed ab, nie von den Aktionen (bestehende Eigenschaft, bleibt per Test abgesichert). Der Zufall des Agenten (Exploration, Gleichstand) nutzt einen eigenen Zufallsgenerator.
- **Neue feste Regel: Maximalgrün.** Hat eine Achse seit `max_green` Sekunden Grün (Startwert 60 s) und wartet auf der anderen Achse mindestens ein Fahrzeug, leitet die Umgebung den Wechsel selbst ein. Echte Steuergeräte kennen diese Regel ebenfalls. Allein garantiert sie keine Fairness: Eine Steuerung könnte die Hauptachse bis zum Maximalgrün halten und der Nebenstrasse jeweils nur das Mindestgrün geben.
- **Neue feste Regel: Wartezeit-Schutz [Sheyla].** Niemand soll unbegrenzt warten. Wartet auf der roten Achse ein Fahrzeug seit `max_wait` Sekunden (Startwert 90 s), erzwingt die Umgebung den Wechsel, sobald das Mindestgrün erfüllt ist. Wartet auf der grünen Achse ein Fahrzeug so lange, wird ein Wechselwunsch ignoriert. Haben beide Achsen solche Fahrzeuge, hat die Achse mit der längsten Wartezeit Vorrang. Ziel ist, dass die längste Wartezeit bei nicht überlasteter Nachfrage nahe bei `max_wait` begrenzt bleibt; die genaue Formulierung darf der Umsetzer anpassen, solange Tests das belegen. Die Regel gilt für alle Steuerungen und wird nicht gelernt. Jeder Eingriff wird gezählt (Kennzahl für Kapitel 3 und 4). Ob der Agent den Schutz in seinem Zustand sieht, entscheidet der Umsetzer.
- **Anfahrverlust [Claude].** In den ersten 2 Sekunden einer Grünphase fährt noch kein Fahrzeug ab (Startwert, konfigurierbar). Das ist realistischer und macht jeden Wechsel etwas teurer, sodass der Agent zwischen „wechseln“ und „Grün nutzen“ abwägen muss. Die Vorabschätzung zeigt, dass die Grundaussagen damit gleich bleiben. Bestehende Tests werden entsprechend angepasst.
- Pro Fahrzeug wird die Wartezeit festgehalten, damit Perzentile (z. B. 95 %) und die längste Wartezeit je Richtung auswertbar sind.

### 6.2 Szenarien

Szenarien liegen als JSON in `configs/scenarios/` und beschreiben die Ankunftswahrscheinlichkeit je Zufahrt und Sekunde, optional abschnittsweise über die Zeit. Startwerte, die bei der Kalibrierung angepasst werden dürfen:

| Szenario | Nord/Süd | Ost/West | Zweck |
|---|---|---|---|
| `normal` | 0.12–0.15 | 0.12–0.15 | Kapitel 1 |
| `rushhour_ns` | 0.30–0.35 | 0.08–0.10 | Kapitel 2–4 |
| `rushhour_ow` | 0.08–0.10 | 0.30–0.35 | Training/Test, Abendspitze |
| `wechsel` (Kann) | erst NS-, dann OW-lastig | | Anpassung ohne Neutraining |

Kalibrierziel: Unter dem Tagesplan (siehe 6.5) ist die Hauptachse in der Rushhour stark, aber nicht hoffnungslos überlastet (Auslastung etwa 0.85–0.95), damit Staus sichtbar sind und sich trotzdem auflösen können. Eine Episode dauert 3600 simulierte Sekunden.

### 6.3 Lernproblem

- **Aktionen:** 0 = Grün halten, 1 = Wechsel anfordern (wie bisher). Unzulässige Wechsel (vor Mindestgrün, während Räumung) werden von der Umgebung ignoriert.
- **Zustand:** relativ zur aktuellen Grünachse, damit der Agent „meine Seite / andere Seite“ lernt und die Tabelle klein bleibt:
  - Warteschlange der grünen Achse (Summe beider Zufahrten), in Klassen
  - Warteschlange der roten Achse, in Klassen
  - Dauer der aktuellen Grünphase, in Klassen (vor Mindestgrün / kurz / mittel / lang)
  - Räumung läuft ja/nein

  Startwert für die Warteschlangen-Klassen: 0, 1–2, 3–5, 6–9, 10–14, 15–24, 25+. Das ergibt wenige hundert Zustände. Die Klassen sind eine Näherung; der Umsetzer prüft, ob feinere Klassen messbar helfen.
- **Belohnung:** minus die Anzahl wartender Fahrzeuge nach dem Schritt (wie bisher). Aufsummiert ist das genau die negative Gesamtwartezeit in Fahrzeugsekunden; die Belohnung erklärt sich damit in einem Satz.
- **Algorithmus:** tabellarisches Q-Learning wie in der Vorlesung (Woche 6), ein Schritt pro Sekunde. Startwerte: α = 0.1, γ zwischen 0.95 und 0.99 (eine Sekunde pro Schritt verlangt einen längeren Horizont als im Übungsbeispiel), ε fällt linear von 1.0 auf 0.05.

### 6.4 Training

- **Ein Agent für alle Szenarien.** Jede Trainingsepisode zieht zufällig ein Szenario und leicht gestreute Ankunftsraten. Die Botschaft „Eine gelernte Strategie funktioniert bei normalem Verkehr und in der Rushhour“ ist stärker als ein Agent pro Szenario.
- Die Q-Tabelle wird an festgelegten Episoden gespeichert (mindestens die Stände für Kapitel 3) und am Ende als JSON. Die finalen Q-Tabellen sind klein und werden in `models/` versioniert, damit Andrea Replays erzeugen kann, ohne neu zu trainieren.
- Mehrere Trainingsläufe mit verschiedenen Seeds (Richtwert 5), damit die Streuung zwischen Agenten berichtet werden kann. Die Lernkurve für Kapitel 3 ist der Mittelwert über diese Läufe.
- Training läuft in reinem Python; der Umsetzer misst die Laufzeit früh und kürzt bei Bedarf Episodenzahl oder Episodenlänge.

### 6.5 Vergleichssteuerungen

- **Tagesplan (Hauptgegner in allen vier Kapiteln) [Sheyla]:** eine feste Ampel mit eigener Grünzeit je Achse. Sie läuft unverändert in jedem Szenario, wie ein fester Plan in der Praxis den ganzen Tag läuft.
  - [Claude] Eingestellt wird sie per Rastersuche auf Validierungs-Seeds, und zwar **optimal innerhalb des Modells** (Grünzeiten von Mindestgrün bis Maximalgrün), nicht mit „realistischen“ Zeiten aus echten Städten. Die würden in unserem zeitlich gerafften Modell die feste Ampel künstlich schwächen.
  - [Claude] Die Szenarien werden nach Stunden eines Tages gewichtet, nicht nach Wirkung auf die Geschichte: 12 h normal, 2 h Morgenspitze Nord–Süd, 2 h Abendspitze Ost–West (also 0.75 / 0.125 / 0.125). Gewichte und Raster werden vor der ersten Auswertung festgelegt und nicht nachträglich angepasst.
- **Bester fester Plan je Szenario:** dieselbe Rastersuche, aber getrennt pro Szenario. Erscheint im Gesamtergebnis (Kapitel 4) als ehrliche Gegenprobe auf die Frage „Warum nicht einfach einen Rushhour-Plan?“.
- **Verkehrsabhängige Faustregel (Soll) [Claude]:** wechseln, wenn die eigene Seite leer ist und drüben jemand wartet; es gelten dieselben festen Regeln. In der Vorabschätzung war sie so gut, wie der Agent bestenfalls werden kann. Sie erscheint nicht im Duell, sondern in Kapitel 4 als Pointe: Der Agent hat eine solche Strategie selbst gelernt. Schneidet der Agent deutlich schlechter ab als die Faustregel, gehört das ehrlich in „Grenzen & Ethik“.

### 6.6 Auswertung

- Getrennte Seeds: Training (eigener Bereich), Validierung für die Rastersuche (z. B. 20 Seeds), Test (z. B. 50 Seeds). Testseeds werden nie zum Einstellen verwendet.
- Kennzahlen je Lauf: mittlere Wartezeit pro angekommenem Fahrzeug (inklusive noch wartender), Gesamtwartezeit, 95-%-Wartezeit, längste Wartezeit je Richtung, Eingriffe des Wartezeit-Schutzes, Durchsatz, Restschlange am Ende.
- Weil beide Steuerungen dieselben Autos sehen, werden Läufe paarweise verglichen: mittlere Differenz mit Streuung und „in X von 50 Läufen besser“.
- Ergebnisse (Rohdaten) landen in `outputs/` (nicht versioniert). Die finalen Grafiken und eine Ergebnistabelle für Präsentation und Bericht kommen nach `docs/results/` (versioniert).
- Ein Befehl erzeugt alle Zahlen neu aus Seeds und gespeicherten Q-Tabellen.

### 6.7 Demo-Läufe und Replay-Export

- **Auswahl des Demo-Laufs:** Für jedes Kapitel wird der Test-Seed genommen, dessen paarweise Verbesserung dem Median aller Testläufe am nächsten liegt. Die Folie sagt das dazu („typischer Lauf, Median aus 50“). Damit ist die Demo nachweislich nicht ausgesucht.
- **Ausschnitt:** Das Widget spielt ein Zeitfenster aus diesem Lauf ab (Richtwert 10–15 simulierte Minuten), damit ein Kapitel bei mehrfachem Tempo in ein bis zwei Minuten läuft und die Datei klein bleibt.
- **Export:** Python schreibt pro Kapitel eine JSON-Datei mit Szenario, Seed, Auswahlbegründung und pro Steuerung und Sekunde: Warteschlangen je Zufahrt, Signalzustand (Grünachse, Gelb, alle Rot), Abfahrten, kumulierte Wartezeit, längste Wartezeit je Richtung. Für den Agenten zusätzlich die Q-Werte beider Aktionen und die gewählte Aktion. Kapitel 3 enthält die Läufe der Trainingsstände und die Lernkurve; Kapitel 4 zusätzlich die Ergebnistabelle über alle Testläufe. Spaltenweise speichern, damit die Dateien klein bleiben.

### 6.8 Widget

- Eine HTML-Vorlage im Repo (`widget/`), aus der ein Skript pro Kapitel eine eigenständige HTML-Datei mit eingebetteten Lauf-Daten baut. Diese Dateien werden in die Kapitel-Folien eingebettet.
- Das Widget spielt nur ab und rechnet nichts nach. Die Anzeige „Grün für niemanden“ (Grünachse leer, auf der roten Achse wartet mindestens ein Fahrzeug) darf es aus den exportierten Daten ableiten.
- Gestaltung: Schrift Lato, Hell-Modus, Primärfarbe #4073D6, Erfolg #43a047, Fehler #d32f2f. Rot und Grün stehen für die Signale; die beiden Steuerungen werden zusätzlich über Beschriftung unterschieden, nicht nur über Farbe. Das Widget muss inline (rund 750 × 422 px), bühnenfüllend auf dem Beamer (16:9) und im Hochformat lesbar sein.
- (Soll) Der lokale Python-Server kann denselben Player mit frisch berechneten Läufen für beliebige Seeds ausliefern. Damit gibt es eine einzige Player-Implementierung, und die Rückfallebene ohne Internet sieht genauso aus wie die Präsentation.

### 6.9 Struktur im Repo

Ergänzungen zur bestehenden Struktur (Namen darf der Umsetzer anpassen):

```text
configs/scenarios/        Szenarien als JSON
src/smart_traffic/
  simulation/             + Szenario-Lader, reset/step-Schnittstelle, Maximalgrün
  agents/                 + Zustandskodierung, Q-Tabelle speichern/laden, Plan je Achse
  training/               Trainingsschleife mit Zwischenständen
  evaluation/             Rastersuche, Testläufe, Kennzahlen, Grafiken
  replay/                 Demo-Auswahl und JSON-Export
widget/                   Player-Vorlage und Build-Skript
models/                   finale Q-Tabellen (versioniert)
docs/results/             finale Grafiken und Tabellen (versioniert)
```

`docs/design.md`, `docs/roadmap.md` und das README werden beim Umsetzen an dieses Dokument angepasst.

## 7. Prioritäten und grober Zeitplan [Claude]

**Muss:** Szenarien, Umgebungsschnittstelle, Maximalgrün, Wartezeit-Schutz, Anfahrverlust, Zustandskodierung, Training mit Zwischenständen, Tagesplan und bester Plan je Szenario, Auswertung über Seeds, Replay-Export, Widget für alle vier Kapitel, Präsentation.
**Soll:** verkehrsabhängige Faustregel, Detail-Panel mit Q-Werten, lokaler Server liefert denselben Player, Lernkurve über mehrere Trainingsläufe.
**Kann:** Szenario `wechsel`, ein einzelnes Auto hervorheben, Umrechnung in „Stunden weniger Warten pro Tag“.

| Woche | Inhalt |
|---|---|
| 2.–8.11. | Szenarien, Umgebungsschnittstelle, feste Regeln (Maximalgrün, Wartezeit-Schutz, Anfahrverlust), Zustand, Training, Tests |
| 9.–15.11. | Vergleichspläne, Auswertung über Seeds, erste Ergebnisse. **Prüfpunkt:** Schlägt der Agent den Tagesplan in der Rushhour? Falls nein, zuerst Zustand/Belohnung/Training verbessern. |
| 16.–22.11. | Replay-Export, Widget-Player |
| 23.–29.11. | Präsentation, Kapitel-Folien, Ergebnisgrafiken |
| ab 30.11. | Feinschliff, Probelauf auf dem Beamer, Dokumentation, Puffer |

## 8. Erfolgskriterien

- **Rushhour:** Die lernende Ampel hat auf den Testläufen eine klar tiefere mittlere Wartezeit als der Tagesplan, in der grossen Mehrheit der gepaarten Läufe (Richtwert ≥ 90 %), und der Vorsprung ist deutlich grösser als die Streuung zwischen Seeds.
- **Normaler Verkehr:** tiefere mittlere Wartezeit als der Tagesplan; der Vorsprung in der Rushhour ist grösser als bei normalem Verkehr.
- **Fairness:** Die längste Wartezeit je Richtung bleibt durch den Wartezeit-Schutz begrenzt (Tests belegen das). Der trainierte Agent löst den Schutz auf den Testläufen höchstens selten aus; die Zahl der Eingriffe und die längste Wartezeit je Richtung werden für alle Steuerungen offen gezeigt.
- **Ehrlichkeit:** Der Abstand zum besten festen Plan je Szenario und zur verkehrsabhängigen Faustregel wird berichtet, wie auch immer er ausfällt.
- **Reproduzierbarkeit:** Alle Zahlen, Grafiken und Replays lassen sich mit dokumentierten Befehlen aus Seeds und gespeicherten Q-Tabellen neu erzeugen; Tests und CI sind grün.
- **Präsentation:** Alle vier Kapitel laufen auf einem Beamer; die lokale Rückfallebene ist erprobt.

Verfehlt der Agent ein Kriterium trotz Nachbesserung, wird das Ergebnis trotzdem ehrlich berichtet und in „Grenzen & Ethik“ eingeordnet.

## 9. Risiken und Rückfallebenen

| Risiko | Umgang |
|---|---|
| Agent schlägt den Tagesplan nicht | Prüfpunkt in Woche 2; Klassen, γ, Explorationsplan, Trainingsdauer anpassen. Notfalls ehrlich berichten. |
| Agent bleibt deutlich hinter der Faustregel | Als Befund in „Grenzen & Ethik“ einordnen (z. B. Informationsverlust durch Zustandsklassen); Präsentationsbotschaft entsprechend vorsichtiger formulieren. |
| Training in reinem Python zu langsam | Früh messen; Episoden kürzen oder weniger Seeds. |
| Widget-Grenzen (Grösse, iframe) | Pro Kapitel eine eigene Datei, kürzerer Ausschnitt, spaltenweise Daten. |
| Kein Internet am Präsentationstag | Lokaler Server mit demselben Player; zusätzlich eine Bildschirmaufnahme pro Kapitel. |
| Andrea hat wenig Zeit | Aufgaben unabhängig zuschneiden; nichts auf dem kritischen Pfad hängt allein an Andrea. |

## 10. Dem Umsetzer überlassen

Genaue Klassengrenzen und Lernparameter, Dateinamen und CLI-Befehle, das genaue JSON-Schema des Replays, die visuelle Ausgestaltung des Widgets innerhalb von 6.8, Teststruktur, Anzahl Seeds innerhalb der Richtwerte. Ebenso: welcher der Trainingsläufe als Demo-Agent dient (Vorgabe: nach derselben Median-Logik wie in 6.7, nicht der beste), wie das Erfolgskriterium über Trainings- und Testläufe zusammengefasst wird, welches Zeitfenster das Widget zeigt und wie es seine Daten bekommt.

## 11. Noch offen, aber nicht blockierend [Sheyla]

- Genaues Präsentationsdatum und Dauer: bestimmt, wie lang die Kapitel-Demos sein dürfen.
- Wo die Präsentation liegt und ob Andrea dort Zugriff bekommt.
- Ob zusätzlich ein schriftlicher Bericht verlangt ist und in welcher Form.
