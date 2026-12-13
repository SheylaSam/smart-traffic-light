"""Baut docs/widget/q-core.html: Vorlage plus Q-Tabellen und Lernkurve des Demo-Agenten und eingebettete Schriften.

Die Datei läuft danach ohne Server und ohne Internet. Schriften: Orbitron und JetBrains Mono (SIL OFL 1.1,
Lizenztexte in src/smart_traffic/replay/fonts/).
"""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "src" / "smart_traffic" / "replay" / "qcore.html"
OUT = ROOT / "docs" / "widget" / "q-core.html"
SUMMARY = ROOT / "docs" / "results" / "summary.md"
FONTS = TEMPLATE.parent / "fonts"
FONT_FACES = (("Orbitron", "Orbitron-latin.woff2", "400 900"), ("JetBrains Mono", "JetBrainsMono-latin.woff2", "100 800"))


def demo_run() -> int:
    """Der Demo-Agent der Auswertung (Median-Regel), wie ihn `smart-traffic evaluate` in summary.md festhält."""
    found = re.search(r"Demo-Agent: `agent_run(\d+)`", SUMMARY.read_text(encoding="utf-8"))
    if not found:
        raise SystemExit(f"Kein Demo-Agent in {SUMMARY.relative_to(ROOT)}; zuerst smart-traffic evaluate --figures docs/results")
    return int(found.group(1))


def rows(path: Path) -> list:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [[*e["state"], round(e["values"][0], 4), round(e["values"][1], 4)] for e in data["q"]]


def main() -> None:
    run = demo_run()
    folder = ROOT / "models" / f"run{run}"
    payload = {f"ep{int(n)}": rows(folder / f"q_ep{n}.json") for n in ("0000", "0050", "0500")}
    payload["curve5"] = [[e, round(v, 3)] for e, v in json.loads((folder / "curve.json").read_text(encoding="utf-8"))]
    payload["run"] = run
    html = TEMPLATE.read_text(encoding="utf-8")
    marker = "/*QDATA*/null"
    if marker not in html:
        raise SystemExit("Platzhalter /*QDATA*/null fehlt in der Vorlage")
    faces = "".join(
        "@font-face{font-family:'%s';font-style:normal;font-weight:%s;font-display:swap;"
        "src:url(data:font/woff2;base64,%s) format('woff2')}" % (family, weights, base64.b64encode((FONTS / name).read_bytes()).decode())
        for family, name, weights in FONT_FACES)
    if "/*FONTS*/" not in html:
        raise SystemExit("Platzhalter /*FONTS*/ fehlt in der Vorlage")
    html = html.replace("/*FONTS*/", faces)
    OUT.write_text(html.replace(marker, json.dumps(payload, separators=(",", ":"))), encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    main()
