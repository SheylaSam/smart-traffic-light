from importlib.resources import files
import json
import re
from pathlib import Path
import tempfile
import unittest

from smart_traffic.replay.build import MAX_DATA_BYTES, build_widget, embed, write_widgets

CHAPTER = {"chapter": 2, "title": "Rushhour", "caption": "x </script> y \u2028 & <!-- > \u2029", "duel": []}
DATA_TAG = '<script id="replay-data" type="application/json">'


def template() -> str:
    return files("smart_traffic.replay").joinpath("player.html").read_text(encoding="utf-8")


def embedded(html: str) -> str:
    return html.split(DATA_TAG, 1)[1].split("</script>", 1)[0]


class BuildTests(unittest.TestCase):
    def test_template_has_single_placeholder(self):
        text = template()
        self.assertEqual(text.count("__REPLAY_DATA__"), 1)
        self.assertEqual(text.count(f"{DATA_TAG}__REPLAY_DATA__</script>"), 1)
        self.assertIn('<meta name="viewport"', text)
        self.assertIn('<html lang="de', text)

    def test_template_loads_nothing_but_the_optional_font(self):
        text = template()
        self.assertNotIn("<script src", text)
        hosts = set(re.findall(r"(?:https?:)?//([\w.-]+\.[a-z]{2,})", text))
        self.assertEqual(hosts, {"fonts.googleapis.com", "fonts.gstatic.com"})
        self.assertIn('"Helvetica Neue", Arial', text)  # works offline with the fallback

    def test_embedding_is_script_safe(self):
        html = build_widget(CHAPTER)
        self.assertNotIn("__REPLAY_DATA__", html)
        body = embedded(html)
        for unsafe in ("</", "<!--", "<", ">", "&", "\u2028", "\u2029"):
            self.assertNotIn(unsafe, body)
        self.assertEqual(json.loads(body), CHAPTER)

    def test_embed_is_compact_json_that_keeps_umlauts(self):
        chapter = {"title": "Fairness & Ergebnis", "caption": "Grün für niemanden", "values": [1, 2.5]}
        text = embed(chapter)
        self.assertEqual(json.loads(text), chapter)
        self.assertIn("Grün für niemanden", text)
        self.assertIn('"values":[1,2.5]', text)
        self.assertIn("\\u0026", text)

    def test_build_widget_fills_a_given_template(self):
        self.assertEqual(build_widget({"a": "<b>"}, template="<p>__REPLAY_DATA__</p>"),
                         '<p>{"a":"\\u003cb\\u003e"}</p>')
        for broken in ("<p></p>", "__REPLAY_DATA__ __REPLAY_DATA__"):
            with self.assertRaises(ValueError):
                build_widget(CHAPTER, template=broken)

    def test_build_widget_refuses_more_than_one_megabyte_of_data(self):
        self.assertEqual(MAX_DATA_BYTES, 1_000_000)
        big = {**CHAPTER, "caption": "ä" * (MAX_DATA_BYTES // 2)}  # two bytes each in UTF-8
        with self.assertRaises(ValueError) as caught:
            build_widget(big, template="__REPLAY_DATA__")
        self.assertIn("1 MB", str(caught.exception))

    def test_write_widgets(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "in").mkdir()
            for n in (10, 2, 1):
                Path(d, "in", f"kapitel-{n}.json").write_text(json.dumps({**CHAPTER, "chapter": n}), encoding="utf-8")
            Path(d, "in", "notes.json").write_text("{}")
            paths = write_widgets(Path(d, "in"), Path(d, "out", "nested"))
            self.assertEqual([p.name for p in paths], ["kapitel-1.html", "kapitel-2.html", "kapitel-10.html"])
            for path, n in zip(paths, (1, 2, 10)):
                self.assertEqual(path.parent, Path(d, "out", "nested"))
                self.assertEqual(json.loads(embedded(path.read_text(encoding="utf-8")))["chapter"], n)
            with self.assertRaises(FileNotFoundError) as caught:
                write_widgets(Path(d, "out"), Path(d, "x"))
            self.assertIn("kapitel-", str(caught.exception))
            self.assertIn("export-replays", str(caught.exception))
            self.assertFalse(Path(d, "x").exists())


if __name__ == "__main__":
    unittest.main()
