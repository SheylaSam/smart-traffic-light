# Präsentation und Video

[`index.html`](index.html) ist die Präsentation, und dieselbe Seite wird als Video aufgenommen. Sie ist auch der einfachste Weg, das ganze Projekt anzuschauen: Alles, was die Kapitel-Widgets in [`docs/widget/`](../widget/README.md) einzeln zeigen, ist hier eingebaut. Sie hat 13 Folien im Format 16:9. Sechs davon sind Live-Ansichten in 3D, alle aus [`duell3d.html`](duell3d.html): der Problem-Film, die vier Kapitel als Duell und «So denkt die Ampel». Die übrigen Folien bauen sich animiert auf; auf der Titelfolie läuft die 3D-Stadt im Hintergrund.

| Nr. | Folie | Inhalt |
|---|---|---|
| 1 | Titel | Team, Modul |
| 2 | Problem und Use Case | Film in 3D, rund 50 Sekunden: Rushhour, feste Ampel, «Grün für niemanden», Auftrag des Tiefbauamts, unsere Frage |
| 3 | Methode | Agent, Umgebung, Zustand, Belohnung |
| 4 | Baukasten | Acht Bausteine als Kacheln ([Details und Antworten auf Nachfragen](kurskonzepte.md)) |
| 5–7 | Kapitel 1–3 | Live in 3D: normaler Verkehr, Rushhour, die Ampel lernt (Umschalter 0 / 50 / 500 Episoden, Knopf «Lernkurve») |
| 8 | So denkt die Ampel | Live in 3D: was die Ampel sieht, was sie für Halten und Wechseln erwartet, was sie tut |
| 9 | Kapitel 4 | Live in 3D: Fairness und Ergebnis (Knopf «Ergebnistabelle») |
| 10 | Ehrlicher Vergleich | Tagesplan, bester Plan, Faustregel, lernende Ampel |
| 11–12 | Grenzen & Ethik | [Text und Bericht-Fassung](grenzen-ethik.md) |
| 13 | Fazit & Ausblick | |

## Öffnen

Doppelklick auf `index.html`, am besten in Chrome. Die Seite braucht keinen Server, sie muss aber im Repo-Ordner liegen bleiben, weil sie `duell3d.html`, `data/` und `vendor/` lädt.

**Offline:** Die 3D-Bibliothek three.js liegt in [`vendor/`](vendor/README.md), die 3D-Ansichten brauchen kein Internet. Aus dem Netz kommt nur die Schrift Lato; ohne Netz erscheint eine Ersatzschrift.

## Das 3D-Duell

`duell3d.html?k=1` bis `?k=4` zeigt je Kapitel zwei gleiche Miniatur-Städte nebeneinander: links die feste Ampel, rechts die lernende, mit denselben Autos. Die Ansicht **rechnet nichts**: Sie zeichnet die Sekunde für Sekunde aufgezeichneten Schlangen, Ampelphasen und Abfahrten aus den Kapitel-Widgets. Jedes Auto bekommt daraus eine Ankunfts- und eine Abfahrtssekunde; nur die Bewegung dazwischen (Anfahren, Aufrücken, Bremsen) ist Darstellung.

- Der Haltebalken und die Ampelmasten zeigen die Phase. Ein gelber Ring auf der Kreuzung und die Marke «Grün für niemanden» erscheinen nach derselben Regel wie im Kapitel-Widget.
- Zähler: Wartezeit aller Autos in Minuten (aufgezeichnete Fahrzeugsekunden geteilt durch 60), «Grün für niemanden» in Sekunden, längste Wartezeit je Richtung, Schutz-Eingriffe.
- Die Kamera zieht zurück, wenn die Schlangen länger werden, auf beiden Seiten gleich.
- Am Ende steht das Ergebnis für den Ausschnitt, die ganze Stunde und das Mittel über die 50 Testläufe.

Die Daten in `data/kapitel-<n>.js` sind eine Kopie aus den Kapitel-Widgets. Nach `smart-traffic build-widget` neu erzeugen mit:

```bash
python scripts/build_praesentation.py
```

## Der Problem-Film (Folie 2)

`duell3d.html?k=2&story=1` zeigt nur die feste Ampel in der Rushhour und blendet sechs Texte ein. Er läuft von selbst, unten links sind Pause und «von vorn». Zum Proben springt `&at=25` direkt zu Sekunde 25.

| Sekunde | Text |
|---|---|
| 0 | Montagmorgen, 7.30 Uhr: Rushhour auf der Hauptachse |
| 6 | So viele Autos warten gerade (zählt live mit) |
| 13 | Die Ampel schaltet nach festem Zeitplan; die Marke «Grün für niemanden» erscheint, wenn es im Bild passiert |
| 25 | Wartezeit aller Autos in den 15 Minuten und Sekunden «Grün für niemanden» |
| 34 | Use Case: Tiefbauamt, weniger Wartezeit ohne Umbau, drei Punkte nacheinander |
| 47 | Kann eine Ampel das selbst lernen? |

Die Zahlen kommen aus demselben aufgezeichneten Lauf wie Kapitel 2 (feste Ampel, Seed 2018). Der Startpunkt wird so gewählt, dass in Szene 3 wirklich «Grün für niemanden» zu sehen ist.

## So denkt die Ampel (Folie 8)

`duell3d.html?k=2&mind=1` zeigt nur die lernende Ampel und daneben drei Schritte:

1. **Das sieht sie:** Autos auf Grün, Autos auf Rot, Dauer der Grünphase. Das ist der Zustand, bevor er für die Q-Tabelle in Klassen gerundet wird.
2. **Das erwartet sie:** die beiden Q-Werte der Sekunde, als positive Zahl (−Q). Q ist die erwartete, mit γ = 0,98 abgezinste Summe der Belohnungen, also der wartenden Autos je Sekunde. Im Video kurz sagen: «erwartete Wartesekunden aller Autos ab jetzt, spätere zählen etwas weniger».
3. **Das tut sie:** Halten oder Wechseln. Ein Schloss erscheint, solange Mindestgrün (5 s) oder Räumung (3 s) den Wechsel sperren.

Die Q-Werte sind beim Aufzeichnen des Laufs mitgeschrieben worden (`replay.q`), die Seite schlägt nichts selbst nach. Die Ansicht startet mit Tempo 1×, damit man mitlesen kann.

Wer das Training selbst ausprobieren will, öffnet Andreas Kontrollzentrum [Q·CORE](../widget/q-core.html). Es ist nicht mehr Teil der Folien, weil es für ein Video zu viel auf einmal zeigt.

## Bedienung

| Taste | Wirkung |
|---|---|
| → oder Bild ↓ | nächste Folie (funktioniert auch mit einem Presenter-Klicker) |
| ← oder Bild ↑ | vorherige Folie |
| N | Sprechtext ein- und ausblenden |
| F | Vollbild |
| ? | Hilfe |

Auf den Live-Folien gehen die Tasten nach einem Klick ins Widget an das Widget (Leertaste = Abspielen). Weitergeblättert wird dann mit den Pfeilen am rechten Rand. Ruht die Maus 2,5 Sekunden, verschwinden Pfeile, Fortschrittsbalken und Mauszeiger. Beim Verlassen einer Live-Folie wird das Widget angehalten, beim nächsten Besuch startet es von vorn.

Mit `#5` am Ende der Adresse startet die Seite direkt auf Folie 5.

## Video

Das abgegebene Video ist eine Aufnahme dieser Seite mit Sprechtext, alle 13 Folien in gut 7 Minuten. Die Videodatei liegt wegen ihrer Grösse nicht im Repo.

So nehmt ihr die Präsentation selbst neu auf:

1. `index.html` in Chrome öffnen, mit **F** ins Vollbild.
2. Aufnahme starten: auf dem Mac **Cmd + Shift + 5** → «Gesamten Bildschirm aufnehmen», unter «Optionen» das Mikrofon wählen. Alternativ das Teams-Meeting mit sich selbst aufnehmen oder OBS.
3. Sprechtext: Mit **N** einblenden, auf einem zweiten Gerät lesen oder ausdrucken (der Text steht auch in `kurskonzepte.md` und `grenzen-ethik.md`). Für die Aufnahme ausblenden.
4. Die 3D-Kapitel starten von selbst mit Tempo 16×. Für schöne Fahrbewegungen kurz auf 2× oder 4× schalten, zum Vorspulen auf 32×. Kapitel 3 zuerst mit 0 Episoden zeigen, dann auf 500 umschalten. «So denkt die Ampel» läuft mit 1×; mit der Pause-Taste eine Entscheidung anhalten und erklären.
5. Richtwert: 8 bis 10 Minuten. Alle Sprechtexte zusammen dauern gesprochen knapp 6 Minuten (rund 4 auf den statischen Folien, 2 auf den Live-Folien); dazu kommt die Zeit, in der die Live-Ansichten laufen.

Am einfachsten nehmt ihr jede Folie einzeln auf und schneidet danach zusammen (QuickTime oder iMovie). So kann jede Person ihre Teile sprechen.

## Quellen der Zahlen

Alle Zahlen auf den Folien stammen aus [`docs/results/summary.md`](../results/summary.md) (Demo-Agent Lauf 5, 50 Test-Seeds) und [Experiment 2](../results_exp2/README.md). Ändern sich die Ergebnisse, müssen Folie 10 bis 13 von Hand nachgeführt werden; die Live-Folien bauen sich mit `smart-traffic build-widget` und `scripts/build_praesentation.py` neu.
