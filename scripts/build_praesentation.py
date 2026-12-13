"""Copies the replay data of the four chapter widgets into docs/praesentation/data/ for the 3D view.

The 3D duel (docs/praesentation/duell3d.html) only draws what the chapter widgets already contain;
it simulates nothing. Run after `smart-traffic build-widget`:

    python scripts/build_praesentation.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDGETS = ROOT / "docs" / "widget"
TARGET = ROOT / "docs" / "praesentation" / "data"
PATTERN = re.compile(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', re.S)


def chapter_data(number: int) -> dict:
    html = (WIDGETS / f"kapitel-{number}.html").read_text(encoding="utf-8")
    match = PATTERN.search(html)
    if not match:
        raise SystemExit(f"kapitel-{number}.html enthält keine Replay-Daten")
    return json.loads(match.group(1))


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for number in (1, 2, 3, 4):
        data = json.dumps(chapter_data(number), ensure_ascii=False, separators=(",", ":"))
        # A script file instead of JSON: the page must also work from file:// without a server.
        path = TARGET / f"kapitel-{number}.js"
        path.write_text(f"window.CHAPTER = {data};\n", encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1000:.0f} kB")


if __name__ == "__main__":
    main()
