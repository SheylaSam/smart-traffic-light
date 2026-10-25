# Modell und Experimentplan

## Erste Simulationsversion

- Ein Zeitschritt entspricht einer Sekunde.
- Reihenfolge der Zufahrten: Nord, Süd, Ost, West.
- Pro Zufahrt kommt mit einer festgelegten Wahrscheinlichkeit ein Fahrzeug pro Sekunde an. Zufahrten sind im ersten Modell unabhängig.
- Pro grüner Zufahrt kann ein Fahrzeug pro Sekunde passieren; keine Abbieger, Fussgänger oder begrenzten Strassenkapazitäten.
- Aktionen: Grün beibehalten (0) oder Phasenwechsel anfordern (1).
- Ein Wechsel wird erst nach der Mindestgrünzeit akzeptiert. Während der konfigurierten Gelb-/Räumungszeit passieren keine Fahrzeuge.
- Reward: negative Anzahl der nach dem Schritt wartenden Fahrzeuge. Über alle Schritte ergibt das die negative kumulierte Wartezeit in Fahrzeugsekunden.
- Am Horizont noch wartende Fahrzeuge bleiben in der Auswertung sichtbar; ihre bisherige Wartezeit zählt mit.

## Geplanter Lernzustand

Diskretisierte Warteschlangen aller vier Zufahrten, aktuelle Grünachse, diskretisierte Grünphasendauer sowie verbleibende Räumungszeit. Die Zustandsdiskretisierung ist eine Approximation und muss auf Informationsverlust geprüft werden.

## Evaluation

1. Auf getrennten Seeds trainieren, Parameter abstimmen und abschliessend testen.
2. Feste Grünzeiten auf Validierungsszenarien sinnvoll abstimmen.
3. Beide Steuerungen auf identischen Testankünften vergleichen.
4. Mehrere Trainings- und Test-Seeds verwenden und Streuung berichten.
5. Gleichmässigen Verkehr, asymmetrische Rushhour und einen Richtungswechsel untersuchen.
6. Kumulierte Wartezeit, Durchsatz, Restwarteschlangen sowie Wartezeiten je Zufahrt berichten. Für mittlere und maximale individuelle Wartezeit muss die Simulation noch Ankunftszeitpunkte protokollieren.

## Offene Entscheidungen

- Queue-Bins, maximale Phasendauer und ggf. Begrenzung langer Rotzeiten.
- Trainingsumfang, Lernrate, Diskontierung und Exploration.
- Fairness: vorab messbares Kriterium und akzeptable Grenzwerte definieren.
- Visualisierung erst nach Prüfung von Simulation und Messgrössen ergänzen.
