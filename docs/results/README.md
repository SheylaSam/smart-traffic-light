# Ergebnisse des Gesamtlaufs und Prüfung der Erfolgskriterien

Stand: 31.10.2026 · Code-Stand: Commit `f8fdd25` · Grundlage: [Spec](../superpowers/specs/2026-10-31-lernende-ampel-design.md), Abschnitt 8 (Erfolgskriterien) und Abschnitt 6.2 (Kalibrierziel)

Dieses Dokument hält den ersten vollständigen Lauf fest: was gerechnet wurde, wie lange es dauerte, welche Zahlen herauskamen und ob die Erfolgskriterien erfüllt sind. Alle Zahlen stammen unverändert aus dem Lauf. Es wurde nach dem Lauf nichts nachjustiert (weder Klassen, Lernrate, Gewichte noch Raster), und die Test-Seeds wurden nie zum Einstellen oder Trainieren verwendet.

## Kurzfassung

- **Rushhour, Normal und Fairness sind erfüllt; die Ehrlichkeit ist berichtet** (Abstände zu bestem Plan und Faustregel stehen unten). Die **Reproduzierbarkeit** ist für Zahlen und Grafiken erfüllt; Replays und der CI-Lauf sind noch offen. Das sind die fünf Kriteriengruppen der Tabelle unten.
- Der Demo-Agent (Lauf 5) senkt die mittlere Wartezeit gegenüber dem Tagesplan um **55,0 % in der Rushhour Nord–Süd**, **54,2 % in der Rushhour Ost–West** und **26,2 % bei normalem Verkehr**, jeweils in 50 von 50 gepaarten Test-Läufen.
- Die ehrliche Einordnung: Der **beste feste Plan je Szenario** ist deutlich stärker als der Tagesplan; gegen ihn schrumpft der Vorsprung des Agenten auf 3 bis 8 Prozentpunkte. Die **Faustregel** ist ungefähr so gut wie der Agent. In der Rushhour liegen die fünf trainierten Agenten auf beiden Seiten von ihr; bei normalem Verkehr ist keiner besser.
- Der Agent löst den Wartezeit-Schutz auf den Test-Seeds nie aus (0 Eingriffe).

## Was wurde gelaufen

Die drei Schritte von `scripts/reproduce.sh`, einzeln ausgeführt mit allen Standardwerten:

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

Ausgewertet wurden 8 Steuerungen × 3 Szenarien × 50 Seeds = 1200 Episoden. Beide Steuerungen eines Vergleichs sehen jeweils dieselben Autos (gleicher Seed). Verbesserung und Gewinnquote sind je Seed gegen den Tagesplan gepaart; „±“ ist die Streuung über die 50 Seeds.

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

Verbesserung gegenüber dem Tagesplan (± Streuung über die Seeds); die Gewinnquote ist bei jeder Steuerung und jedem Szenario 100 %:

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
| **Fairness:** Wartezeit-Schutz greift beim Agenten höchstens selten ein (Vorgabe: im Mittel unter 1 pro Stunde) | 0,0 Eingriffe pro Episode (1 Episode = 1 Stunde) in allen drei Szenarien, ebenso bei allen fünf Läufen | erfüllt |
| Fairness: längste Wartezeit je Richtung offen gezeigt | Tabelle unten, höchster Wert des Demo-Agenten 68 s | erfüllt (berichtet) |
| **Ehrlichkeit:** Abstand zu `bester_plan` und `faustregel` je Szenario berichtet | Abschnitt „Ehrlicher Vergleich“ unten | erfüllt (berichtet) |
| **Reproduzierbarkeit** (Spec 8: Zahlen, Grafiken und Replays aus Seeds und Q-Tabellen neu erzeugbar, Tests und CI grün) | Zahlen und Grafiken: die drei Befehle von `scripts/reproduce.sh` einzeln ausgeführt (das Skript selbst nicht am Stück), ein zweiter Lauf von `tune`, `train` und `evaluate --figures` lieferte Pläne, Q-Tabellen, Lernkurven, `rows.json`, `summary.json`, `summary.md` und alle drei PNGs byte-identisch (geprüft mit `cmp`, gleicher Rechner, Python 3.14.3, matplotlib 3.11.2); 85 Tests lokal grün | für Zahlen und Grafiken erfüllt; Replays (noch nicht gebaut) und CI (Branch nicht gepusht, noch nicht gelaufen) offen |

Alle fünf Läufe erfüllen die Rushhour-Kriterien: Die kleinste Verbesserung ist 52,9 % (Nord–Süd) und 51,8 % (Ost–West), die Gewinnquote überall 100 %. Das Kriterium „Präsentation“ aus Spec 8 (Hazu, Beamer, lokale Rückfallebene) ist nicht Teil dieses Laufs und noch offen.

### Fairness im Detail

Längste Wartezeit einer Zufahrt in Sekunden (Maximum über alle 50 Test-Seeds) und Eingriffe des Wartezeit-Schutzes (Mittel pro Episode):

| Szenario | Tagesplan | Bester Plan | Faustregel | Demo-Agent (Lauf 5) | Agenten, Läufe 1–5 (Spanne) |
|---|---|---|---|---|---|
| `normal` | 24 | 32 | 22 | 37 | 26 bis 47 |
| `rushhour_ns` | 87 | 80 | 31 | 68 | 47 bis 68 |
| `rushhour_ow` | 95 | 66 | 32 | 66 | 46 bis 68 |

- Eingriffe des Wartezeit-Schutzes: 0 bei allen Steuerungen und Szenarien ausser beim **Tagesplan in `rushhour_ow`**: Dort griff er insgesamt 2-mal in 50 Episoden ein (Mittel 0,04 pro Episode; `summary.md` zeigt gerundet 0,0, der genaue Wert steht in `outputs/evaluation/summary.json`, Feld `guard_interventions`).
- Der höchste Wert des Tagesplans, 95 s, liegt knapp über den 90 s der Schutzregel. Das passt zu 90 s plus Räumung (3 s) und Anfahrverlust (2 s) bis zur Abfahrt. Kein Wert eines Agenten liegt über 68 s.
- In der Rushhour hat der Agent eine kürzere längste Wartezeit als der Tagesplan (68 s gegen 87 s und 66 s gegen 95 s). **Bei normalem Verkehr ist sie dagegen länger**: 37 s beim Demo-Agenten und bis zu 47 s bei Lauf 4, gegen 24 s beim Tagesplan und 22 s bei der Faustregel. Der Agent senkt dort die mittlere Wartezeit, nimmt dafür aber einzelne längere Wartezeiten in Kauf.

![Längste Wartezeit einer Zufahrt je Szenario und Steuerung](fairness.png)

## Ehrlicher Vergleich mit dem besten Plan und der Faustregel

**Gegen den besten festen Plan je Szenario:** Der Demo-Agent hat in allen drei Szenarien die niedrigere mittlere Wartezeit (6,5 gegen 7,2 s bei `normal`, 7,0 gegen 7,5 s in beiden Rushhour-Szenarien). Seine Verbesserung gegenüber dem Tagesplan ist grösser um 8,4 Prozentpunkte (`normal`, 26,2 % gegen 17,8 %), 3,2 Prozentpunkte (`rushhour_ns`, 55,0 % gegen 51,8 %) und 3,5 Prozentpunkte (`rushhour_ow`, 54,2 % gegen 50,7 %). Auch die beiden schwächsten Läufe (1 und 2) liegen in der Rushhour mit 7,3 s unter den 7,5 s des besten Plans. Der Grossteil des Vorsprungs gegenüber dem Tagesplan kommt also schon daher, dass ein fester Plan zum Szenario passt; der Agent bringt gegen einen solchen Plan nur noch einen kleinen Zusatzgewinn.

**Gegen die Faustregel** (wechseln, wenn die eigene Seite leer ist und drüben jemand wartet): Der Demo-Agent ist bei der mittleren Wartezeit auf dem Niveau der Faustregel (`normal` 6,5 gegen 6,5 s, Rushhour 7,0 gegen 7,0 s; Verbesserung 26,2 % gegen 26,3 %, 55,0 % gegen 54,7 % und 54,2 % gegen 53,8 %). Die fünf Läufe streuen mehr als dieser Abstand. In der Rushhour liegen sie auf beiden Seiten: Zwei Läufe sind schlechter (7,3 s), einer gleich gut (7,0 s) und zwei besser (Lauf 3 mit 6,8 s, Lauf 4 mit 6,4 bzw. 6,5 s) als die Faustregel mit 7,0 s. Bei normalem Verkehr ist kein Lauf besser als die Faustregel (6,5 s gegen 6,5 bis 6,7 s). **Der Agent ist also nicht klar besser als die Faustregel.** Bei der längsten Wartezeit ist die Faustregel in allen Szenarien deutlich besser (31 und 32 s gegen 66 bis 68 s in der Rushhour beim Demo-Agenten).

Für die Präsentation heisst das: Die Zahlen stützen, dass der Agent das Niveau der Faustregel erreicht. Sie stützen nicht, dass er sie schlägt.

## Lernkurve

![Lernkurve des Agenten auf Rushhour Nord–Süd](lernkurve.png)

Mittlere Wartezeit der Greedy-Strategie in `rushhour_ns` auf den Validierungs-Seeds 1000–1002, Mittel über die fünf Läufe (kleinster bis grösster Lauf in Klammern); [`models/run*/curve.json`](../../models) enthält alle Punkte:

| Trainingsepisoden | Mittlere Wartezeit |
|---|---|
| 0 (untrainiert) | 59,1 s (58,6 bis 59,3) |
| 50 | 13,7 s (10,5 bis 18,1) |
| 500 | 7,0 s (6,5 bis 7,4) |

Der Tagesplan liegt auf denselben Seeds bei 16,3 s (gestrichelte Linie). Der untrainierte Agent ist erwartungsgemäss viel schlechter als der Tagesplan; nach 50 Episoden liegt er im Mittel schon darunter (13,7 s gegen 16,3 s). Zwischen den Läufen bleibt auch nach 500 Episoden ein Unterschied (6,5 bis 7,4 s), der grösser ist als der Abstand zwischen Demo-Agent und Faustregel.

## Grenzen dieser Zahlen

- Drei Szenarien mit konstanter Nachfrage, ein vereinfachtes Warteschlangenmodell ohne Abbieger, Fussgänger oder Strassenkapazität; keine validierte Verkehrsplanung.
- Der Vorsprung gegenüber dem Tagesplan hängt davon ab, wie dieser eingestellt ist. Er ist hier nach dem Modell optimal für die gewichtete Tagesmischung und nicht absichtlich schwach gewählt; ein Tagesplan mit anderen Gewichten würde andere Zahlen ergeben.
- 50 Test-Seeds und fünf Trainingsläufe sind wenig. Die Streuung zwischen den Trainingsläufen (zum Beispiel 6,4 bis 7,3 s in der Rushhour) ist die grössere Unsicherheit als die Streuung zwischen den Test-Seeds.
- Die Zustandsklassen sind eine Näherung. Ob feinere Klassen, ein anderes γ oder mehr Episoden den Abstand zur Faustregel schliessen, ist nicht untersucht; es wurde bewusst nichts nachjustiert.

## Dateien und Neuerzeugung

| Datei | Inhalt |
|---|---|
| [`summary.md`](summary.md) | vollständige Ergebnistabelle aller Steuerungen |
| [`wartezeit.png`](wartezeit.png) | mittlere Wartezeit je Szenario und Steuerung |
| [`fairness.png`](fairness.png) | längste Wartezeit je Szenario und Steuerung |
| [`lernkurve.png`](lernkurve.png) | Lernkurve, Mittel und Spanne über fünf Läufe |
| [`../../models/plans.json`](../../models/plans.json) | Tagesplan und beste Pläne je Szenario |
| [`../../models/training.json`](../../models/training.json) | Beschreibung des Trainings (Läufe, Episoden, Zwischenstände) |
| `../../models/run1` … `run5` | Q-Tabellen nach 0, 50 und 500 Episoden und Lernkurve je Lauf |

Neu erzeugen: `bash scripts/reproduce.sh` aus dem Hauptordner (mit `pip install -e ".[analysis]"`). Die Rohdaten (`rows.json`, `summary.json`) entstehen dabei in `outputs/evaluation/` und sind nicht versioniert. Die Zahlen in diesem Dokument stammen aus `summary.md`, `models/` und diesen Rohdaten; ein zweiter Lauf mit denselben Standardwerten lieferte dieselben Dateien. Geprüft mit `cmp` und auf demselben Rechner (Python 3.14.3, matplotlib 3.11.2): `models/plans.json` (zweiter `tune`-Lauf), alle Q-Tabellen, Lernkurven und `training.json` (zweiter `train`-Lauf), `rows.json` und `summary.json` (zweiter `evaluate`-Lauf) sowie `summary.md`, `lernkurve.png`, `wartezeit.png` und `fairness.png` (zweiter `evaluate --figures`-Lauf in einen Temp-Ordner, aus den versionierten `models/`). Ob dasselbe auf einem anderen Rechner oder mit anderen Python- und matplotlib-Versionen gilt, wurde nicht geprüft.
