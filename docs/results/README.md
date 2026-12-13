# Ergebnisse des Gesamtlaufs und Prüfung der Erfolgskriterien

Stand dieses Berichts: 31.10.2026, Branch `feat/kern-training-auswertung` · Grundlage: [Spec](../superpowers/specs/2026-10-31-lernende-ampel-design.md), Abschnitt 8 (Erfolgskriterien) und Abschnitt 6.2 (Kalibrierziel)

Dieses Dokument hält den ersten vollständigen Lauf fest: was gerechnet wurde, wie lange es dauerte, welche Zahlen herauskamen und ob die Erfolgskriterien erfüllt sind. Alle Zahlen stammen unverändert aus dem Lauf. Es wurde nach dem Lauf nichts nachjustiert (weder Klassen, Lernrate, Gewichte noch Raster), und die Test-Seeds wurden nie zum Einstellen oder Trainieren verwendet.

Nach der Durchsicht des Laufs wurde nur `smart-traffic evaluate --figures docs/results` noch einmal ausgeführt, um die Wartezeiten **je Richtung** (Nord/Süd und Ost/West) auszuweisen; vorher stand nur das Maximum über alle vier Zufahrten im Bericht. Pläne und Q-Tabellen in `models/` sind unverändert, und alle vorher berichteten Zahlen sind gleich geblieben (mittlere Wartezeiten, Verbesserungen, Gewinnquoten, Demo-Agent, Eingriffe). Ausserdem zählt der Wartezeit-Schutz einen abgelehnten Wechselwunsch jetzt höchstens einmal je Grünphase statt einmal je abgelehnter Sekunde; auf den Test-Seeds ändert das keine Zahl. Geändert hat sich die Deutung der längsten Wartezeit in der Rushhour, siehe [Fairness im Detail](#fairness-im-detail).

Die Demo-Läufe für die Präsentation (je Kapitel ein typischer Test-Seed, als Widgets mit Replays) stehen in [../widget/README.md](../widget/README.md). `scripts/reproduce.sh` führt seither nach `evaluate` zusätzlich `export-replays` und `build-widget` aus; an den Zahlen dieses Berichts ändert das nichts.

## Kurzfassung

- Von den sechs Kriteriengruppen aus Spec 8 sind **Rushhour, Normal und Fairness erfüllt, die Ehrlichkeit ist berichtet** (Abstände zu bestem Plan und Faustregel stehen unten), die **Reproduzierbarkeit** ist für Zahlen, Grafiken und die Replays der Präsentations-Widgets erfüllt (die CI prüft Tests und Q·CORE bei jedem Push). **Die Präsentation** ist seit Dezember eine eigenständige HTML-Seite ([docs/praesentation/](../praesentation/README.md)) statt einer Hazu-Präsentation; sie läuft ohne Server und ohne Internet, am Beamer wurde sie nicht erprobt.
- Der Demo-Agent (Lauf 5) senkt die mittlere Wartezeit gegenüber dem Tagesplan um **55,0 % in der Rushhour Nord–Süd**, **54,2 % in der Rushhour Ost–West** und **26,2 % bei normalem Verkehr**, jeweils in 50 von 50 gepaarten Test-Läufen.
- Die ehrliche Einordnung: Der **beste feste Plan je Szenario** ist deutlich stärker als der Tagesplan; gegen ihn schrumpft der Vorsprung des Agenten auf 3,2 bis 8,5 Prozentpunkte. Die **Faustregel** ist ungefähr so gut wie der Agent. In der Rushhour liegen die fünf trainierten Agenten auf beiden Seiten von ihr; bei normalem Verkehr ist keiner besser.
- **Je Richtung betrachtet** entlastet der Agent in der Rushhour vor allem die Hauptachse: Dort wartet ein Fahrzeug im Mittel 6,3 statt 17,6 s, höchstens 22 statt 87 s (Rushhour Nord–Süd). Die Nebenstrasse wartet im Mittel rund 1 s länger als beim Tagesplan (9,4 statt 8,4 s) und im schlechtesten Fall 68 statt 23 s. Die längste Wartezeit liegt beim Agenten also auf der Nebenstrasse, beim Tagesplan auf der Hauptachse.
- Der Agent löst den Wartezeit-Schutz auf den Test-Seeds nie aus (0 Eingriffe); auch die 68 s bleiben unter den 90 s, ab denen der Schutz eingreift.

## Was wurde gelaufen

Die drei Befehle, die `scripts/reproduce.sh` zur Zeit dieses Laufs enthielt (seither hat das Skript fünf Schritte, dazu `export-replays` und `build-widget`), einzeln ausgeführt mit allen Standardwerten:

```bash
smart-traffic tune
smart-traffic train
smart-traffic evaluate --figures docs/results
```

| Baustein | Wert |
|---|---|
| Szenarien (Ankunftswahrscheinlichkeit je Zufahrt und Sekunde, Nord/Süd – Ost/West) | `normal` 0,13 – 0,13 · `rushhour_ns` 0,33 – 0,09 · `rushhour_ow` 0,09 – 0,33; je 3600 Sekunden |
| Feste Regeln für alle Steuerungen | Mindestgrün 5 s, Räumung 3 s, Maximalgrün 60 s, Wartezeit-Schutz 90 s, Anfahrverlust 2 s |
| Tagesplan-Gewichte | `normal` 0,75 · `rushhour_ns` 0,125 · `rushhour_ow` 0,125 |
| Rastersuche | Grünzeiten von 5 bis 60 s, grob in 5-s-Schritten, dann ±4 s verfeinert |
| Validierungs-Seeds (Einstellen der festen Pläne) | 1000–1019 (20 Seeds) |
| Test-Seeds (Auswertung) | 2000–2049 (50 Seeds), nie zum Einstellen oder Trainieren verwendet |
| Agent | tabellarisches Q-Learning, α = 0,1, γ = 0,98, ε linear von 1,0 auf 0,05, 500 Episoden je Lauf, je Episode ein zufälliges Szenario mit ±15 % gestreuten Ankunftsraten |
| Zustand | Warteschlange der grünen Achse und der roten Achse (je 7 Klassen), Dauer der Grünphase (4 Klassen), Räumung ja/nein |
| Trainingsläufe | 5 (Seeds 1–5), Q-Tabellen nach 0, 50 und 500 Episoden |
| Verglichene Steuerungen | `tagesplan` (Baseline), `bester_plan` (je Szenario eingestellt), `faustregel`, `agent_run1` … `agent_run5` |

Ausgewertet wurden 8 Steuerungen × 3 Szenarien × 50 Seeds = 1200 Episoden. Beide Steuerungen eines Vergleichs sehen jeweils dieselben Autos (gleicher Seed). Verbesserung und Gewinnquote sind je Seed gegen den Tagesplan gepaart; „±“ ist die Streuung über die 50 Seeds (Stichproben-Standardabweichung).

## Laufzeit

Gemessen auf einem Mac (Apple M4), Python 3.14.3, ein Prozess:

| Schritt | Laufzeit |
|---|---|
| `smart-traffic tune` | 7 min 22 s |
| `smart-traffic train` | 55 s |
| `smart-traffic evaluate --figures docs/results` | 20 s |
| **Gesamt** | **rund 8 min 40 s** |

Die Rastersuche dominiert. Training und Auswertung brauchen keine Zusatzbibliotheken, nur die Grafiken brauchen matplotlib.

## Die festen Pläne

Eingestellt auf den Validierungs-Seeds ([`models/plans.json`](../../models/plans.json)):

| Plan | Grün Nord–Süd | Grün Ost–West |
|---|---|---|
| **Tagesplan** (ein Plan für alle Szenarien) | **15 s** | **15 s** |
| Bester Plan `normal` | 8 s | 8 s |
| Bester Plan `rushhour_ns` | 21 s | 7 s |
| Bester Plan `rushhour_ow` | 7 s | 21 s |

Der Tagesplan ist symmetrisch, weil die beiden Rushhour-Szenarien gleich gewichtet sind.

## Kalibrierung: Auslastung der Hauptachse

Spec 6.2 verlangt unter dem Tagesplan in der Rushhour eine starke, aber nicht hoffnungslose Überlastung der Hauptachse (Auslastung etwa 0,85–0,95). Berechnung für `rushhour_ns` (Hauptachse Nord–Süd, Ankunftsrate 0,33 je Zufahrt):

```text
Auslastung = 0.33 / ((green_ns − startup_loss) / (green_ns + green_ow + 2 · clearance))
           = 0.33 / ((15 − 2) / (15 + 15 + 2 · 3))
           = 0.33 / (13 / 36) = 0.33 / 0.361 = 0.914
```

**Auslastung 0,914, im Zielbereich 0,85–0,95: erfüllt.** Für `rushhour_ow` ist das Ergebnis wegen des symmetrischen Plans dasselbe. Die Staus sind sichtbar (Tagesplan: 15,6 s mittlere Wartezeit gegen 8,8 s bei normalem Verkehr) und bleiben beherrschbar: Die mittlere Wartezeit liegt bei rund 15 s und nicht bei Minuten.

## Der Demo-Agent

Nach Spec 6.7 und 10 ist der Demo-Agent nicht der beste Lauf, sondern der Lauf, dessen Verbesserung in `rushhour_ns` dem Median der fünf Läufe am nächsten liegt. Die Verbesserungen der Läufe 1 bis 5 sind 52,9 %, 52,9 %, 56,2 %, 58,3 % und 55,0 %, der Median ist 55,0 %. **Demo-Agent ist Lauf 5** (Q-Tabelle [`models/run5/q_ep0500.json`](../../models/run5/q_ep0500.json)). Der beste Lauf wäre Lauf 4 gewesen.

## Ergebnisse auf den Test-Seeds

Mittlere Wartezeit pro angekommenem Fahrzeug in Sekunden (± Streuung über die Seeds). Die vollständige Tabelle mit allen fünf Läufen steht in [`summary.md`](summary.md).

| Szenario | Tagesplan | Bester Plan | Faustregel | Demo-Agent (Lauf 5) | Agenten, Läufe 1–5 (Spanne) |
|---|---|---|---|---|---|
| `normal` | 8,8 ± 0,2 | 7,2 ± 0,2 | 6,5 ± 0,1 | 6,5 ± 0,1 | 6,5 bis 6,7 |
| `rushhour_ns` | 15,6 ± 1,7 | 7,5 ± 0,2 | 7,0 ± 0,1 | 7,0 ± 0,1 | 6,4 bis 7,3 |
| `rushhour_ow` | 15,4 ± 1,9 | 7,5 ± 0,2 | 7,0 ± 0,1 | 7,0 ± 0,1 | 6,5 bis 7,3 |

Verbesserung gegenüber dem Tagesplan (± Streuung über die Seeds); die Gewinnquote ist bei jeder Steuerung und jedem Szenario 100 % (50 von 50 Seeds):

| Szenario | Bester Plan | Faustregel | Demo-Agent (Lauf 5) | Agenten, Läufe 1–5 (Spanne) |
|---|---|---|---|---|
| `normal` | 17,8 % ± 2,5 | 26,3 % ± 2,1 | 26,2 % ± 2,1 | 23,4 % bis 26,2 % |
| `rushhour_ns` | 51,8 % ± 5,2 | 54,7 % ± 4,6 | 55,0 % ± 4,6 | 52,9 % bis 58,3 % |
| `rushhour_ow` | 50,7 % ± 5,5 | 53,8 % ± 4,9 | 54,2 % ± 5,0 | 51,8 % bis 57,5 % |

![Mittlere Wartezeit je Szenario und Steuerung](wartezeit.png)

## Erfolgskriterien

Zahlen des Demo-Agenten (Lauf 5) auf den 50 Test-Seeds; wo es etwas über die fünf Läufe zu sagen gibt, steht das dabei.

| Kriterium | Zahl | Verdikt |
|---|---|---|
| **Rushhour Nord–Süd:** Verbesserung > 0 | 55,0 % | erfüllt |
| Rushhour Nord–Süd: Gewinnquote ≥ 0,9 | 100 % (50 von 50 Seeds) | erfüllt |
| Rushhour Nord–Süd: Verbesserung > Streuung | 55,0 % gegen 4,6 Prozentpunkte Streuung über die Seeds; zwischen den fünf Läufen streut die Verbesserung mit 2,3 Prozentpunkten (Standardabweichung) | erfüllt |
| **Rushhour Ost–West:** Verbesserung > 0 | 54,2 % | erfüllt |
| Rushhour Ost–West: Gewinnquote ≥ 0,9 | 100 % (50 von 50 Seeds) | erfüllt |
| Rushhour Ost–West: Verbesserung > Streuung | 54,2 % gegen 5,0 Prozentpunkte Streuung über die Seeds; zwischen den fünf Läufen 2,5 Prozentpunkte | erfüllt |
| **Normal:** Verbesserung > 0 | 26,2 % | erfüllt |
| Normal: kleiner als in beiden Rushhour-Szenarien | 26,2 % gegen 55,0 % (Nord–Süd) und 54,2 % (Ost–West) | erfüllt |
| **Fairness:** längste Wartezeit je Richtung durch den Wartezeit-Schutz begrenzt, Tests belegen das | `tests/test_rules.py::test_wait_guard_bounds_adversarial_controller`: Eine Steuerung, die die Hauptachse so lange wie möglich hält und der Nebenstrasse nur das Mindestgrün gibt, kommt bei Rushhour-Ankünften auf drei Seeds auf höchstens 102 s (der Test verlangt höchstens 105 s und mindestens einen Eingriff). Auf den Test-Seeds ist der höchste Wert aller Steuerungen 95 s (Tagesplan, Ost/West in `rushhour_ow`), der höchste eines Agenten 68 s | erfüllt |
| Fairness: Wartezeit-Schutz greift beim Agenten höchstens selten ein (Vorgabe: im Mittel unter 1 pro Stunde) | 0,00 Eingriffe pro Episode (1 Episode = 1 Stunde) in allen drei Szenarien, ebenso bei allen fünf Läufen; gezählt wird jeder erzwungene Wechsel einmal und ein abgelehnter Wechselwunsch höchstens einmal je Grünphase | erfüllt |
| Fairness: Eingriffe und längste Wartezeit je Richtung für alle Steuerungen offen gezeigt | je Richtung (Nord/Süd, Ost/West) für alle acht Steuerungen in [`summary.md`](summary.md), [`fairness.png`](fairness.png) und im Abschnitt „Fairness im Detail“, dort auch die mittlere Wartezeit je Richtung. Der Agent verschiebt in der Rushhour die längste Wartezeit auf die Nebenstrasse (68 s gegen 23 s beim Tagesplan); das ist offen berichtet, kein Verstoss gegen das Kriterium | erfüllt (berichtet) |
| **Ehrlichkeit:** Abstand zu `bester_plan` und `faustregel` je Szenario berichtet | Abschnitt „Ehrlicher Vergleich“ unten | erfüllt (berichtet) |
| **Reproduzierbarkeit** (Spec 8: Zahlen, Grafiken und Replays aus Seeds und Q-Tabellen neu erzeugbar, Tests und CI grün) | Zahlen und Grafiken: die damals drei Befehle von `scripts/reproduce.sh` einzeln ausgeführt (das Skript selbst nicht am Stück; seither hat es fünf Schritte), ein zweiter Lauf von `tune`, `train` und `evaluate --figures` lieferte Pläne, Q-Tabellen, Lernkurven, `rows.json`, `summary.json`, `summary.md` und alle drei PNGs byte-identisch (geprüft mit `cmp`, gleicher Rechner, Python 3.14.3, matplotlib 3.11.2); für die neu erzeugten Dateien mit den Kennzahlen je Richtung erneut geprüft (zweiter `evaluate --figures`-Lauf); 93 Tests lokal grün zur Zeit des Laufs. Replays und Widgets: `export-replays` und `build-widget` zweimal hintereinander aus denselben `models/` und derselben Auswertung ausgeführt, die vier Widgets byte-identisch (geprüft mit `shasum`, gleicher Rechner); nach dem Widget-Ausbau 141 Tests lokal grün | für Zahlen, Grafiken und Replays erfüllt; CI (Branch nicht gepusht, noch nicht gelaufen) offen |

Alle fünf Läufe erfüllen die Rushhour-Kriterien: Die kleinste Verbesserung ist 52,9 % (Nord–Süd) und 51,8 % (Ost–West), die Gewinnquote überall 100 %. Das Kriterium „Präsentation“ aus Spec 8 (damals: Hazu, Beamer, lokale Rückfallebene) ist nicht Teil dieses Laufs; die Präsentation ist inzwischen die HTML-Seite in [docs/praesentation/](../praesentation/README.md).

### Fairness im Detail

Nord/Süd sind die Zufahrten Nord und Süd, Ost/West die Zufahrten Ost und West. In `rushhour_ns` ist Nord/Süd die Hauptachse, in `rushhour_ow` Ost/West.

Mittlere Wartezeit je Richtung in Sekunden: Wartezeit aller Fahrzeuge, die auf dieser Achse angekommen sind (noch wartende eingeschlossen), geteilt durch ihre Anzahl, gemittelt über die 50 Test-Seeds:

| Szenario | Richtung | Tagesplan | Bester Plan | Faustregel | Demo-Agent (Lauf 5) | Agenten, Läufe 1–5 (Spanne) |
|---|---|---|---|---|---|---|
| `normal` | Nord/Süd | 8,8 | 7,3 | 6,5 | 6,5 | 6,5 bis 6,7 |
| `normal` | Ost/West | 8,8 | 7,2 | 6,5 | 6,5 | 6,5 bis 6,8 |
| `rushhour_ns` | Nord/Süd (Hauptachse) | 17,6 | 5,2 | 6,4 | 6,3 | 5,3 bis 6,5 |
| `rushhour_ns` | Ost/West (Nebenstrasse) | 8,4 | 15,7 | 9,1 | 9,4 | 9,4 bis 11,4 |
| `rushhour_ow` | Nord/Süd (Nebenstrasse) | 8,4 | 15,7 | 9,1 | 9,4 | 9,4 bis 11,3 |
| `rushhour_ow` | Ost/West (Hauptachse) | 17,3 | 5,2 | 6,5 | 6,3 | 5,4 bis 6,5 |

Längste Wartezeit je Richtung in Sekunden: Maximum über alle 50 Test-Seeds und beide Zufahrten der Achse:

| Szenario | Richtung | Tagesplan | Bester Plan | Faustregel | Demo-Agent (Lauf 5) | Agenten, Läufe 1–5 (Spanne) |
|---|---|---|---|---|---|---|
| `normal` | Nord/Süd | 23 | 30 | 20 | 25 | 25 bis 47 |
| `normal` | Ost/West | 24 | 32 | 22 | 37 | 25 bis 46 |
| `rushhour_ns` | Nord/Süd (Hauptachse) | 87 | 19 | 19 | 22 | 22 bis 28 |
| `rushhour_ns` | Ost/West (Nebenstrasse) | 23 | 80 | 31 | 68 | 47 bis 68 |
| `rushhour_ow` | Nord/Süd (Nebenstrasse) | 23 | 66 | 32 | 66 | 46 bis 68 |
| `rushhour_ow` | Ost/West (Hauptachse) | 95 | 20 | 21 | 26 | 25 bis 28 |

- **Rushhour: Der Agent entlastet die Hauptachse stark, die Nebenstrasse wartet etwas länger.** In `rushhour_ns` wartet ein Fahrzeug auf der Hauptachse beim Demo-Agenten im Mittel 6,3 statt 17,6 s und höchstens 22 statt 87 s. Auf der Nebenstrasse sind es im Mittel 9,4 statt 8,4 s, also rund 1 s mehr, und im schlechtesten Fall 68 statt 23 s. In `rushhour_ow` ist das Bild gespiegelt (Hauptachse im Mittel 6,3 statt 17,3 s, höchstens 26 statt 95 s; Nebenstrasse 9,4 statt 8,4 s, höchstens 66 statt 23 s). Die längste Wartezeit liegt beim Agenten auf der Nebenstrasse, beim Tagesplan auf der Hauptachse. Eine frühere Fassung dieses Berichts verglich nur das Maximum über alle vier Zufahrten (68 s gegen 87 s) und schloss daraus, der Agent habe in der Rushhour die kürzere längste Wartezeit. Das stellte zwei verschiedene Richtungen gegeneinander und war falsch.
- Im Mittel belasten die anderen vier Läufe die Nebenstrasse stärker als der Demo-Agent: 10,2 bis 11,4 s (`rushhour_ns`) bzw. 10,2 bis 11,3 s (`rushhour_ow`) gegen 9,4 s. Bei der längsten Wartezeit ist es umgekehrt: Der Demo-Agent hat in `rushhour_ns` mit 68 s den höchsten Wert aller fünf Läufe (die anderen 47 bis 60 s) und in `rushhour_ow` mit 66 s den zweithöchsten (die anderen 46 bis 68 s).
- Verhungern lässt kein Agent die Nebenstrasse: Der höchste Wert eines Agenten ist 68 s und liegt unter den 90 s, ab denen der Schutz eingreift; bei keinem Agenten musste er eingreifen.
- Der **beste feste Rushhour-Plan** behandelt die Nebenstrasse im Mittel deutlich schlechter als der Agent (15,7 gegen 9,4 s, bei 5,2 s auf der Hauptachse). Bei der längsten Wartezeit auf der Nebenstrasse ist er in `rushhour_ns` schlechter (80 gegen 68 s) und in `rushhour_ow` gleich (66 gegen 66 s).
- Die **Faustregel** hat in der Rushhour auf beiden Achsen die kürzere längste Wartezeit als der Demo-Agent (Hauptachse 19 gegen 22 s und 21 gegen 26 s, Nebenstrasse 31 gegen 68 s und 32 gegen 66 s) und auf der Nebenstrasse auch die tiefere mittlere Wartezeit (9,1 gegen 9,4 s). Auf der Hauptachse liegt der Agent im Mittel knapp vorn (6,3 gegen 6,4 s in `rushhour_ns`, 6,3 gegen 6,5 s in `rushhour_ow`). Auch die Faustregel lässt die Nebenstrasse etwas länger warten als der Tagesplan (9,1 gegen 8,4 s, höchstens 31 bzw. 32 gegen 23 s).
- **Normaler Verkehr:** Der Demo-Agent senkt die mittlere Wartezeit auf beiden Achsen (6,5 gegen 8,8 s). Die längste Wartezeit ist auf Nord/Süd etwa gleich wie beim Tagesplan (25 gegen 23 s), auf Ost/West länger (37 gegen 24 s); über die fünf Läufe reicht sie bis 47 s (Lauf 4, Nord/Süd). Die Faustregel erreicht dieselbe mittlere Wartezeit (6,5 s) mit höchstens 20 und 22 s. Längere Einzelwartezeiten sind für diese mittlere Wartezeit also nicht nötig; die Daten zeigen keinen Zielkonflikt, sondern nur, dass die Strategie des Agenten einzelne Fahrzeuge länger warten lässt.
- **Eingriffe des Wartezeit-Schutzes:** 0 bei allen Steuerungen und Szenarien ausser beim Tagesplan in `rushhour_ow`: 2 Eingriffe in 50 Episoden (0,04 pro Episode; `summary.md` zeigt jetzt zwei Nachkommastellen). Beide sind erzwungene Wechsel im selben Lauf (Seed 2046): Der Tagesplan hielt gerade Grün für die Nebenstrasse Nord/Süd, als auf der Hauptachse Ost/West ein Fahrzeug seit 90 s wartete. Gezählt wird jeder erzwungene Wechsel einmal und ein abgelehnter Wechselwunsch höchstens einmal je Grünphase (vorher: einmal je abgelehnter Sekunde). Auf den Test-Seeds hat keine Steuerung einen Wechsel gegen den Schutz verlangt, deshalb sind die Zahlen unter beiden Zählweisen gleich.
- Der höchste Wert des Tagesplans, 95 s (Ost/West in `rushhour_ow`), liegt knapp über den 90 s der Schutzregel. Das passt zu 90 s plus Räumung (3 s) und Anfahrverlust (2 s) bis zur Abfahrt.

Für Kapitel 4 heisst das: Der Schutz begrenzt die Wartezeit, und der Agent braucht ihn nie. Zu zeigen ist aber auch, dass der Agent in der Rushhour die Nebenstrasse im schlechtesten Fall fast dreimal so lange warten lässt wie der Tagesplan (68 gegen 23 s), im Mittel rund 1 s länger.

Die Grafik zeigt die längste Wartezeit je Richtung; die gestrichelte Linie markiert die 90 s, ab denen der Schutz eingreift.

![Längste Wartezeit je Richtung, Szenario und Steuerung](fairness.png)

## Ehrlicher Vergleich mit dem besten Plan und der Faustregel

**Gegen den besten festen Plan je Szenario:** Der Demo-Agent hat in allen drei Szenarien die niedrigere mittlere Wartezeit (6,5 gegen 7,2 s bei `normal`, 7,0 gegen 7,5 s in beiden Rushhour-Szenarien). Seine Verbesserung gegenüber dem Tagesplan ist grösser um 8,5 Prozentpunkte (`normal`, 26,2 % gegen 17,8 %), 3,2 Prozentpunkte (`rushhour_ns`, 55,0 % gegen 51,8 %) und 3,5 Prozentpunkte (`rushhour_ow`, 54,2 % gegen 50,7 %). Auch die beiden schwächsten Läufe (1 und 2) liegen in der Rushhour mit 7,3 s unter den 7,5 s des besten Plans. Der Grossteil des Vorsprungs gegenüber dem Tagesplan kommt also schon daher, dass ein fester Plan zum Szenario passt; der Agent bringt gegen einen solchen Plan nur noch einen kleinen Zusatzgewinn.

**Gegen die Faustregel** (wechseln, wenn die eigene Seite leer ist und drüben jemand wartet): Der Demo-Agent ist bei der mittleren Wartezeit auf dem Niveau der Faustregel (`normal` 6,5 gegen 6,5 s, Rushhour 7,0 gegen 7,0 s; Verbesserung 26,2 % gegen 26,3 %, 55,0 % gegen 54,7 % und 54,2 % gegen 53,8 %). Die fünf Läufe streuen mehr als dieser Abstand. In der Rushhour liegen sie auf beiden Seiten: Zwei Läufe sind schlechter (7,3 s), einer gleich gut (7,0 s) und zwei besser (Lauf 3 mit 6,8 s, Lauf 4 mit 6,4 bzw. 6,5 s) als die Faustregel mit 7,0 s. Bei normalem Verkehr ist kein Lauf besser als die Faustregel (6,5 s gegen 6,5 bis 6,7 s). **Der Agent ist also nicht klar besser als die Faustregel.** Bei der längsten Wartezeit ist die Faustregel in allen Szenarien und auf beiden Achsen besser als der Demo-Agent, am deutlichsten auf der Nebenstrasse in der Rushhour (31 und 32 s gegen 68 und 66 s); bei normalem Verkehr 20 und 22 s gegen 25 und 37 s (siehe „Fairness im Detail“).

Für die Präsentation heisst das: Die Zahlen stützen, dass der Agent das Niveau der Faustregel erreicht. Sie stützen nicht, dass er sie schlägt.

## Lernkurve

![Lernkurve des Agenten auf Rushhour Nord–Süd](lernkurve.png)

Mittlere Wartezeit der Greedy-Strategie in `rushhour_ns` auf den Validierungs-Seeds 1000–1002, Mittel über die fünf Läufe (kleinster bis grösster Lauf in Klammern); [`models/run*/curve.json`](../../models) enthält alle Punkte:

| Trainingsepisoden | Mittlere Wartezeit |
|---|---|
| 0 (untrainiert) | 59,1 s (58,6 bis 59,3) |
| 50 | 13,7 s (10,5 bis 18,1) |
| 200 | 7,6 s (7,1 bis 8,2) |
| 300 | 7,8 s (7,3 bis 8,2) |
| 350 | 9,7 s (7,9 bis 10,5) |
| 400 | 9,7 s (8,1 bis 13,4) |
| 500 | 7,0 s (6,5 bis 7,4) |

Der Tagesplan liegt auf denselben Seeds bei 16,3 s (gestrichelte Linie). Kurve und Linie nutzen die Validierungs-Seeds 1000–1002, und auf diesen Seeds (sie gehören zu 1000–1019) wurde auch der Tagesplan eingestellt; der Vergleich in dieser Grafik ist deshalb leicht zugunsten des Tagesplans. Die Ergebnisse oben stammen von den getrennten Test-Seeds.

Der untrainierte Agent ist erwartungsgemäss viel schlechter als der Tagesplan; nach 50 Episoden liegt er im Mittel schon darunter (13,7 s gegen 16,3 s). Die Kurve fällt danach nicht gleichmässig: Im Mittel liegt sie nach 200 Episoden bei 7,6 s und nach 300 bei 7,8 s, steigt nach 350 und 400 Episoden wieder auf 9,7 s und erreicht nach 500 Episoden 7,0 s (genau 6,95 s, der tiefste Mittelwert der ganzen Kurve). Die Q-Tabellen nach 500 Episoden sind also ein Schnappschuss eines noch schwankenden Trainings, kein eingeschwungener Endstand. Zwischen den Läufen bleibt auch nach 500 Episoden ein Unterschied (6,5 bis 7,4 s), der grösser ist als der Abstand zwischen Demo-Agent und Faustregel.

## Grenzen dieser Zahlen

- Drei Szenarien mit konstanter Nachfrage, ein vereinfachtes Warteschlangenmodell ohne Abbieger, Fussgänger oder Strassenkapazität; keine validierte Verkehrsplanung.
- Der Vorsprung gegenüber dem Tagesplan hängt davon ab, wie dieser eingestellt ist. Er ist hier per Rastersuche auf den Validierungs-Seeds für die gewichtete Tagesmischung eingestellt (Grünzeiten von 5 bis 60 s) und nicht absichtlich schwach gewählt; ein Tagesplan mit anderen Gewichten oder einem anderen Raster würde andere Zahlen ergeben.
- 50 Test-Seeds und fünf Trainingsläufe sind wenig. Die Streuung zwischen den Trainingsläufen (zum Beispiel 6,4 bis 7,3 s in der Rushhour) ist die grössere Unsicherheit als die Streuung zwischen den Test-Seeds.
- Die Zustandsklassen sind eine Näherung. Ob feinere Klassen, ein anderes γ oder mehr Episoden den Abstand zur Faustregel schliessen, ist nicht untersucht; es wurde bewusst nichts nachjustiert.

## Dateien und Neuerzeugung

| Datei | Inhalt |
|---|---|
| [`summary.md`](summary.md) | vollständige Ergebnistabelle aller Steuerungen, mit mittlerer und längster Wartezeit je Richtung |
| [`wartezeit.png`](wartezeit.png) | mittlere Wartezeit je Szenario und Steuerung |
| [`fairness.png`](fairness.png) | längste Wartezeit je Richtung, Szenario und Steuerung |
| [`lernkurve.png`](lernkurve.png) | Lernkurve, Mittel und Spanne über fünf Läufe |
| [`../../models/plans.json`](../../models/plans.json) | Tagesplan und beste Pläne je Szenario |
| [`../../models/training.json`](../../models/training.json) | Beschreibung des Trainings (Läufe, Episoden, Zwischenstände) |
| `../../models/run1` … `run5` | Q-Tabellen nach 0, 50 und 500 Episoden und Lernkurve je Lauf |

Neu erzeugen: `bash scripts/reproduce.sh` aus dem Hauptordner (mit `pip install -e ".[analysis]"`). Die Rohdaten (`rows.json`, `summary.json`) entstehen dabei in `outputs/evaluation/` und sind nicht versioniert. Die Zahlen in diesem Dokument stammen aus `summary.md`, `models/` und diesen Rohdaten; ein zweiter Lauf mit denselben Standardwerten lieferte dieselben Dateien. Geprüft mit `cmp` und auf demselben Rechner (Python 3.14.3, matplotlib 3.11.2): `models/plans.json` (zweiter `tune`-Lauf), alle Q-Tabellen, Lernkurven und `training.json` (zweiter `train`-Lauf), `rows.json` und `summary.json` (zweiter `evaluate`-Lauf) sowie `summary.md`, `lernkurve.png`, `wartezeit.png` und `fairness.png` (zweiter `evaluate --figures`-Lauf in einen Temp-Ordner, aus den versionierten `models/`). Nach der Ergänzung der Kennzahlen je Richtung wurde `evaluate --figures` zweimal ausgeführt, einmal nach `outputs/evaluation` und `docs/results`, einmal in einen Temp-Ordner: `rows.json`, `summary.json`, `summary.md`, `lernkurve.png`, `wartezeit.png` und `fairness.png` waren byte-identisch, `lernkurve.png` auch mit dem Stand davor. Ob dasselbe auf einem anderen Rechner oder mit anderen Python- und matplotlib-Versionen gilt, wurde nicht geprüft.
