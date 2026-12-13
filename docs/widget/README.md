# Präsentations-Widgets

Vier eigenständige HTML-Dateien, eine pro Kapitel der Präsentation. Jede zeigt zwei Kreuzungen nebeneinander, die **dieselben Autos** sehen: links die feste Ampel (Tagesplan), rechts die lernende Ampel. Die Widgets spielen nur ab, was vorher berechnet wurde; sie rechnen nichts nach und trainieren nichts.

| Datei | Kapitel | Szenario | Seed | Was zu sehen ist |
|---|---|---|---|---|
| [`kapitel-1.html`](kapitel-1.html) | 1 · Normaler Verkehr | `normal` | 2030 | Beide Ampeln bei gleichmässigem Verkehr. Die Anzeige „Grün für niemanden“ (Grünachse leer, auf der roten Achse wartet jemand) zeigt, dass schon die feste Ampel immer wieder umsonst Grün gibt. |
| [`kapitel-2.html`](kapitel-2.html) | 2 · Rushhour | `rushhour_ns` | 2018 | Nord–Süd ist voll. Die feste Ampel gibt der leeren Querstrasse oft Grün, die lernende viel seltener. |
| [`kapitel-3.html`](kapitel-3.html) | 3 · Die Ampel lernt | `rushhour_ns` | 2018 | Derselbe Rushhour-Verkehr; ein Umschalter wählt die lernende Ampel nach 0, 50 oder 500 Trainingsepisoden. Daneben die Lernkurve über die fünf Trainingsläufe. |
| [`kapitel-4.html`](kapitel-4.html) | 4 · Fairness & Ergebnis | `rushhour_ns` | 2018 | Längste Wartezeit je Richtung und die Ergebnistabelle über alle 50 Testläufe: Tagesplan, bester fester Plan, Faustregel, lernende Ampel. |

Jedes Widget spielt die ersten 15 simulierten Minuten (900 s) des gewählten Laufs ab. Bei Start-Tempo 8× dauert das rund zwei Minuten. Am Ende steht, wie sich die Wartezeit in diesem Ausschnitt, im ganzen Lauf über die Stunde und im Mittel über alle Testläufe verändert hat.

## Bedienung

- **Abspielen/Pause** mit der Schaltfläche oder der Leertaste, **Neustart** daneben.
- **Tempo** 1×, 2×, 4×, 8× (Start) oder 16×.
- **Zeitregler** zum Vor- und Zurückspringen; die Pfeiltasten springen um 10 s (am Zeitregler selbst um 1 s).
- **Details einblenden:** Verlauf der kumulierten Wartezeit beider Ampeln, längste Wartezeit je Richtung und „Was denkt die Ampel?“ mit den Q-Werten für „halten“ und „wechseln“ in der aktuellen Sekunde.
- **Kapitel 3:** Umschalter für den Trainingsstand (0, 50, 500 Episoden); die Lernkurve erscheint als Seitenpanel.
- **Kapitel 4:** Die Ergebnistabelle erscheint als Seitenpanel.

## Offline und als Rückfallebene

Jede Datei enthält Player und Replay-Daten und braucht keinen Server. Ein Doppelklick genügt: Sie läuft als Datei ohne Server. Die einzige externe Ressource ist die Schrift Lato von Google Fonts; ohne Internet fällt nur die Schrift auf Helvetica Neue oder Arial zurück. Die vier Dateien sind als Rückfallebene für den Präsentationstag gedacht, falls Hazu oder das Netz ausfällt; mit gesperrtem Netz oder am Beamer wurde das noch nicht erprobt.

## Welcher Seed wird gezeigt und warum

Die Läufe sind nicht ausgesucht. Je Szenario gilt die **Median-Regel**:

1. Für jeden der 50 Test-Seeds (2000–2049) wird die gepaarte Verbesserung des Demo-Agenten gegenüber dem Tagesplan berechnet: `1 − mittlere Wartezeit Agent / mittlere Wartezeit Tagesplan` über die ganze Stunde. Beide sehen in einem Seed dieselben Autos.
2. Gezeigt wird der Seed, dessen Verbesserung dem **Median** über alle 50 am nächsten liegt; bei Gleichstand der kleinere Seed.
3. Der **Demo-Agent** wird nach derselben Regel unter den fünf Trainingsläufen bestimmt (Verbesserung in `rushhour_ns`), nicht als der beste. Das ist Lauf 5, mit der Q-Tabelle nach 500 Episoden.

Ergebnis dieses Gesamtlaufs:

| Szenario | Gezeigter Seed | Verbesserung in diesem Seed | Mittel über 50 Testläufe |
|---|---|---|---|
| `normal` (Kapitel 1) | 2030 | 26,3 % | 26,2 % |
| `rushhour_ns` (Kapitel 2 bis 4) | 2018 | 54,0 % | 55,0 % |

Der gezeigte Lauf liegt damit nahe am Durchschnitt und ist nicht der beste. Die Folie kann das so sagen („typischer Lauf, Median aus 50“); im Widget steht es in der Kopfzeile. Die Mittel über 50 Testläufe stehen so in [`docs/results/summary.md`](../results/summary.md) (Demo-Agent `agent_run5`). Die Werte der gezeigten Seeds stehen dort nicht: Sie kommen aus dem Kapitel-Export (`hour.seed_improvement` in `outputs/replays/kapitel-<n>.json`), der sie gepaart aus `outputs/evaluation/rows.json` berechnet. Das Widget zeigt diese Zahlen nur an und rechnet nichts nach.

## Neu erzeugen

Die Widgets sind versioniert und entstehen aus den Modellen in `models/` und der Auswertung in `outputs/evaluation/`:

```bash
smart-traffic evaluate --figures docs/results   # Rohdaten für den Export; docs/results bleibt unverändert
smart-traffic export-replays                    # outputs/replays/kapitel-1.json … kapitel-4.json
smart-traffic build-widget                      # docs/widget/kapitel-1.html … kapitel-4.html
```

`bash scripts/reproduce.sh` führt diese Schritte nach `tune` und `train` aus. Wurden die Modelle nach `evaluate` neu eingestellt oder trainiert, bricht `export-replays` ab, weil die Duell-Episoden nicht mehr so enden wie in `rows.json`; dann zuerst `evaluate` erneut ausführen. Gleiche Modelle und Seeds ergeben byte-identische Dateien (auf demselben Rechner zweimal gebaut und verglichen). Jede Datei ist zwischen 125 und 245 kB gross und bleibt damit unter 1 MB (Hazu-Grenze für Widget-Daten); `build-widget` bricht sonst mit einer Meldung ab, dann hilft `export-replays --seconds` mit kürzeren Replays. Der Player selbst liegt in [`src/smart_traffic/replay/player.html`](../../src/smart_traffic/replay/player.html).

## Einbettung in Hazu

Hinweis zum Vorgehen; das Hochladen selbst gehört zum nächsten Arbeitspaket (Hazu-Präsentation).

- **Upload:** Pro Kapitel-Item wird die zugehörige Datei als `index.html` hochgeladen (Kapitel 1 → `kapitel-1.html` usw.).
- **Einbettung:** In die Beschreibung des Items kommt ein Datei-Link mit diesen Attributen; `<url>` ist die Adresse des Uploads:

  ```html
  <a class="fr-file" data-artifact-expand="true" data-artifact-auto="true" href="<url>" target="_blank">index.html</a>
  ```

- **In der Präsentation:** Auf der Folie kann das Widget die ganze Bühne füllen. Dafür bekommt der Link, der das Widget auf der Folie trägt (das Bühnenelement am Anfang der Folienbeschreibung), zusätzlich `data-bleed="contain"`. Die Inline-Einbettung in Listen- oder Leseansicht bleibt ohne dieses Attribut. Die Widgets sind für 16:9 ausgelegt (z. B. 1280 × 720 px).

  ```html
  <a class="fr-file" data-artifact-expand="true" data-artifact-auto="true" data-bleed="contain" href="<url>" target="_blank">index.html</a>
  ```

  Die genaue Platzierung ist beim Bau der Präsentation anhand der Hazu-Anleitung zu Präsentationsfolien zu bestätigen.
- **Inline** (im Item selbst) hat das Widget etwa 750 × 422 px. Das Layout ist auf diese Grösse, auf die 16:9-Bühne und auf das Hochformat (ab 390 px Breite) ausgelegt.
- **Vollbild:** Hazu kann das Widget auch im Vollbild öffnen.

## Grenzen

- Die Läufe sind fest: Seed, Szenario und Ausschnitt lassen sich im Widget nicht ändern. Ein lokaler Server, der denselben Player mit frisch berechneten Läufen für beliebige Seeds ausliefert, ist offen (Issue #17).
- Der Ausschnitt zeigt 15 von 60 Minuten. Das Ergebnis über die ganze Stunde und über alle Testläufe steht am Ende des Abspielens und in Kapitel 4.
- Die Simulation ist ein vereinfachtes Lernmodell, keine validierte Verkehrsplanung; die Fahrzeugbilder sind zwischen diskreten Zuständen interpoliert.

## Q·CORE: das Modell live erleben

[`q-core.html`](q-core.html) ist kein Replay, sondern eine Live-Ansicht. Die Simulation läuft im Browser, und die Q-Tabellen von Lauf 5 entscheiden jede Sekunde selbst. Die Datei läuft per Doppelklick, ohne Server und ohne Internet. Daten und Schriften sind eingebettet, rund 150 kB.

Oben schaltet ein Schalter zwischen zwei Modi (Taste M):

- **◉ Fahren:** das fertige Modell erleben. Links wählst du, wer steuert (lernende Ampel nach 0, 50 oder 500 Episoden, Faustregel, feste Ampel), wie viel Verkehr kommt, und kannst einen Stau auslösen.
- **◆ Training:** zusehen, wie das Modell durch Reinforcement Learning lernt (Abschnitt unten).

Die drei Panels:

- **A · Kreuzung:** Die Kugel in der Mitte ist das Modell. Ihre Farbe zeigt, wozu es neigt (Cyan: halten, Magenta: wechseln). Ihr Ring zeigt, wie sicher es ist. Die Autos verfärben sich mit der Wartezeit. Oben rechts steht der Zustand, wie ihn das Modell sieht, unten die Kennzahlen.
- **B · Gedächtnis:** Die Q-Tabelle als 3D-Gelände für die aktuelle Phase der Grünzeit (Achsen: Autos auf Grün × Autos auf Rot). Hoch heisst wechseln, tief heisst halten, dunkel heisst nie erlebt. Der Lichtpunkt zeigt den aktuellen Zustand. Mit der Maus lässt sich das Gelände drehen und einzelne Felder ansehen.
- **C · Entscheidung:** Die zwei erwarteten Zukünfte (−Q ≈ künftige Wartesekunden, abgezinst mit γ = 0,98) als Waage, dazu ein Verlauf über zwei Minuten. Greifen feste Regeln ein (Wartezeit-Schutz, Maximalgrün), erscheint ein Banner „Regel des Menschen“.

Steuern die Faustregel oder die feste Ampel, denkt die trainierte Ampel im Hintergrund mit. „Gleiche Meinung“ zeigt, wie oft sie gleich entschieden hätte. Gegen die Faustregel waren es in einem Probelauf (Rushhour Nord–Süd, 10 min) 98 %. Das ist ein Einzellauf und keine Kennzahl für die Folien.

### Modus „Training“: wie das Reinforcement Learning eingebaut ist

Die Ampel startet mit leerem Gedächtnis und lernt im Browser nach demselben Ablauf wie `training/loop.py`: tabellarisches Q-Learning, α = 0,1, γ = 0,98, ε linear von 1,0 auf 0,05 über 500 Episoden. Jede Episode ist eine Stunde mit zufällig gezogenem Szenario (±15 % gestreut). Alle 10 Episoden misst eine gierige Probefahrt die Lernkurve (Rushhour Nord–Süd, 3 Seeds).

- **Zeitlupe** (oben ▶ Start, +1 s, Tempo 1–8×): Jede Sekunde wird ein Lernschritt gezeigt. Dazu gehören Situation s, Aktion a (🎲 Zufall oder aus Wissen), Belohnung r = −wartende Autos und die Update-Formel mit den echten Zahlen. Im Gedächtnis markiert ein Ring das Feld, das gerade angepasst wurde.
- **Turbo:** rechnet eine Episode pro Bild. Die 500 Episoden laufen in rund 9 Sekunden durch, das Gedächtnis wächst sichtbar, und die Lernkurve sinkt. Zum Vergleich zeigt die Kurve Lauf 5 aus dem Repo (gepunktet) sowie die feste Ampel und die Faustregel auf denselben Probe-Seeds.
- **Gelerntes testen:** übernimmt die live trainierte Tabelle als „★ selbst trainiert“ in den Fahrmodus.

Die Zufallszahlen im Browser sind andere als in Python. Die live trainierte Tabelle ist deshalb ähnlich, aber nicht identisch mit Lauf 5. In Probeläufen kannte sie nach 500 Episoden 269 bis 271 Situationen (Lauf 5: 275). Die Lernkurve endete bei rund 7 s, auf dem Niveau der Faustregel.

### Geführte Demo für die Präsentation

**🎬 Demo** (oben, Taste D oder `q-core.html?demo=1`) führt in sechs Szenen durch die Geschichte:

1. feste Ampel
2. Ampel ohne Wissen
3. Lernen durch Belohnung (Zeitlupe)
4. 500 Stunden im Zeitraffer
5. die trainierte Ampel
6. die Pointe mit der Faustregel

Jede Szene stellt Modus, Steuerung, Verkehr und Tempo selbst ein. Weiter geht es mit „Weiter →“, mit Bild ↓ / Bild ↑ (Presenter-Klicker) oder den Pfeiltasten, beenden mit Esc.

### Bedienung und Parameter

Tasten: Leertaste Start/Pause · → eine Sekunde · M Modus · D Demo · 1–5 Steuerung · N S O W Stau · R Neustart · T Ton · H Hilfe.

URL-Parameter:

| Parameter | Wirkung |
|---|---|
| `intro=0` | ohne Startkarte |
| `demo=1` | Demo ab Szene 1 |
| `brain=agent0\|agent50\|agent500\|faust\|tages` | Steuerung im Fahrmodus |
| `traffic=normal\|rush_ns\|rush_ow` | Verkehr |
| `speed=1\|2\|4\|8` | Tempo |
| `warm=N` | N Sekunden vorrechnen |
| `mode=train&train=N` | Training mit N vortrainierten Episoden öffnen |

### Prüfung und Neubau

- **Gleiche Rechnung wie Python:** `PYTHONPATH=src python scripts/verify_qcore.py` (braucht Node) spielt 12 Stunden-Läufe mit identischen Ankünften in Python und JavaScript ab. Dazu gehören Agent, Faustregel und feste Ampel sowie Überlast-Fälle mit Wartezeit-Schutz und Maximalgrün. Aktionen, Warteschlangen, Wartezeiten und Eingriffe müssen jede Sekunde gleich sein.
- **Klicktest:** `node scripts/e2e_qcore.mjs docs/widget/q-core.html` (braucht Google Chrome; ausserhalb von macOS den Pfad mit `CHROME_PATH=…` angeben) bedient die Seite in einem echten Headless-Chrome über das DevTools-Protokoll. 17 Prüfungen decken Startkarte, Abspielen, alle Steuerungen, Stau, Drehen, Moduswechsel, Zeitlupe, Turbo bis 500 Episoden, Übernehmen, Löschen, Ton, Tasten, Fenstergrössen und Demo ab. Screenshots landen in `outputs/qcore-e2e/`.
- **Neu bauen:** `python scripts/build_qcore.py` setzt Q-Tabellen, Lernkurve und Schriften in die Vorlage `src/smart_traffic/replay/qcore.html` ein. Die Schriften Orbitron und JetBrains Mono stehen unter der SIL Open Font License 1.1; die Lizenztexte liegen in `src/smart_traffic/replay/fonts/`.
- **Stil:** Q·CORE ist bewusst dunkel im Sci-Fi-Stil gehalten und weicht damit vom Hausstil der Kapitel-Widgets ab.
