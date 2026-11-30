"""Check that the browser's inline reading IDs are produced by the course index."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from site_assets import add_widget, inline_exercises, install


class ClientScript(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "/practice.js?" in attrs.get("src", ""):
            self.attrs = attrs


class WidgetBuild(unittest.TestCase):
    def test_inline_ids_are_scoped_to_the_correct_course_page(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets").mkdir()
            (site / "lectures").mkdir()
            page = "lectures/limits.html"
            rows = [dict(href=page + "#bounds", scope="course", title="Bounds", context="Limits", kind="Lecture",
                         text="Example 7. Draw the bounds. Example 8. Find the limit.")]
            (site / "assets/course-search-index.js").write_text("window.courseSearchIndex=" + json.dumps(rows) + ";")
            (site / page).write_text('<html><head><script data-course-search></script></head></html>')
            config = inline_exercises(site)
            self.assertEqual(config, {page: {"bounds": {"Example 7":"1", "Example 8":"2"}}})
            install(site, "https://example.edu/ask")
            parser = ClientScript()
            document = (site / page).read_text()
            parser.feed(document)
            self.assertEqual(parser.attrs["data-page"], page)
            self.assertEqual(json.loads(parser.attrs["data-exercises"]), config[page])
            self.assertTrue((site / "assets/ask-notes/practice.js").is_file())
            self.assertEqual(document, add_widget(document, "../", "https://example.edu/ask", page=page, exercises=config[page]))


if __name__ == "__main__":
    unittest.main()
