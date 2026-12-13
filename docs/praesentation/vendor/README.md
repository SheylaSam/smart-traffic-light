# Fremdbibliotheken

| Datei | Quelle | Lizenz |
|---|---|---|
| `three.min.js` | three.js r159, `build/three.min.js` von cdn.jsdelivr.net/npm/three@0.159.0, unverändert | MIT, siehe `LICENSE-three.txt` |
| `RoundedBoxGeometry.js` | three.js r159, `examples/jsm/geometries/RoundedBoxGeometry.js`, als klassisches Skript verpackt | MIT |

r159 ist die letzte Version mit einem klassischen Skript-Build. Den braucht die Präsentation, weil Chrome ES-Module von `file://` nicht lädt und die Seite per Doppelklick ohne Server laufen soll. Die Datei meldet deshalb beim Laden eine Abkündigung in der Konsole; das ist erwartet.
