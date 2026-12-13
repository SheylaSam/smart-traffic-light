"""Turn chapter replays into self-contained widgets: the player template with the chapter data embedded."""
from importlib.resources import files
import json
from pathlib import Path

PLACEHOLDER = "__REPLAY_DATA__"
MAX_DATA_BYTES = 1_000_000  # keeps each widget small; the limit comes from the earlier plan to embed them in Hazu

# `<`, `>` and `&` could end the <script> element or open a comment in it; U+2028/U+2029 break JavaScript string
# literals in older engines. JSON allows all of them as \u escapes, so the data stays the same.
_SCRIPT_SAFE = str.maketrans({"<": "\\u003c", ">": "\\u003e", "&": "\\u0026",
                              "\u2028": "\\u2028", "\u2029": "\\u2029"})


def embed(chapter: dict) -> str:
    """Compact JSON that can sit inside <script type="application/json"> without ending or breaking it."""
    return json.dumps(chapter, ensure_ascii=False, separators=(",", ":")).translate(_SCRIPT_SAFE)


def player_template() -> str:
    return files("smart_traffic.replay").joinpath("player.html").read_text(encoding="utf-8")


def build_widget(chapter: dict, template: str | None = None) -> str:
    """The widget HTML for one chapter (default template: the packaged player.html)."""
    template = player_template() if template is None else template
    if template.count(PLACEHOLDER) != 1:
        raise ValueError(f"Die Vorlage muss den Platzhalter {PLACEHOLDER} genau einmal enthalten")
    data = embed(chapter)
    size = len(data.encode("utf-8"))
    if size > MAX_DATA_BYTES:
        bytes_text = f"{size:,}".replace(",", "'")
        raise ValueError(f"Kapitel {chapter.get('chapter', '?')}: {bytes_text} Bytes Daten, erlaubt ist höchstens "
                         "1 MB (kürzeres Replay mit `smart-traffic export-replays --seconds` wählen)")
    return template.replace(PLACEHOLDER, data)


def _chapter_order(path: Path) -> tuple[int, str]:
    number = path.stem.removeprefix("kapitel-")
    return (int(number) if number.isdigit() else 1 << 30), path.name


def write_widgets(replays: Path, out: Path) -> list[Path]:
    """Build kapitel-<n>.html in `out` for every kapitel-<n>.json in `replays`, in chapter order."""
    sources = sorted(replays.glob("kapitel-*.json"), key=_chapter_order)
    if not sources:
        raise FileNotFoundError(f"Keine Kapitel-Dateien (kapitel-*.json) in {replays}; "
                                "zuerst `smart-traffic export-replays` ausführen")
    template = player_template()
    pages = [(out / f"{source.stem}.html", build_widget(json.loads(source.read_text(encoding="utf-8")), template))
             for source in sources]  # everything is built before the first file is written
    out.mkdir(parents=True, exist_ok=True)
    for path, html in pages:
        path.write_text(html, encoding="utf-8")
    return [path for path, _ in pages]
