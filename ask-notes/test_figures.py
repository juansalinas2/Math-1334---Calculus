"""Check authored figures at the same boundaries students use for questions."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import app
from course_index import Index, build, figure_for
from export import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from course_search import BookPage


def read_page(site, href):
    parser = BookPage(href, site)
    parser.feed((site / href).read_text())
    return build(parser.entries())


class CourseFigures(unittest.TestCase):
    def test_only_published_course_images_and_exact_exercise(self):
        with TemporaryDirectory() as tmp:
            site = Path(tmp)
            assets = site / "lectures/assets"
            assets.mkdir(parents=True)
            (assets / "bounds.svg").touch()
            (site / "lectures/test.html").write_text("""
                <main><h1>Limits</h1><section id="examples"><h2>Examples</h2>
                <p><strong>Example 7.</strong> Compare the bounds.</p>
                <img src="assets/bounds.svg" alt="Both bounds approach five.">
                <p><strong>Example 8.</strong> Find a limit by substitution.</p>
                <img src="https://outside.example/graph.svg" alt="Unrelated diagram.">
                <img src="assets/missing.png" alt="Unpublished diagram.">
                </section></main>""")
            book = read_page(site, "lectures/test.html")
            key = "lectures/test.html#examples"
            self.assertEqual(figure_for(book[key + "::1"], "")["src"], "lectures/assets/bounds.svg")
            self.assertIn("Both bounds approach five", book[key + "::1"]["text"])
            self.assertIsNone(figure_for(book[key], ""))
            self.assertIsNone(figure_for(book[key + "::2"], ""))
            self.assertNotIn("Unpublished diagram", book[key + "::2"]["text"])

    @unittest.skipUnless((ROOT / "_site/lectures/exam-3-review.html").exists(), "Render notes first")
    def test_exam_and_embedded_squeeze_figures(self):
        site = ROOT / "_site"
        exam = "lectures/exam-3-review.html"
        book = read_page(site, exam)
        shadow = book[exam + "#related-rates-a-moving-shadow"]
        for part in ("", "a", "b"):
            self.assertEqual(figure_for(shadow, part)["src"], "lectures/assets/exam-3-shadow.png")
        sketch = book[exam + "#from-a-formula-to-a-graph"]
        self.assertIsNone(figure_for(sketch, "b"))
        self.assertIsNone(figure_for(sketch, ""))
        self.assertEqual(figure_for(sketch, "e")["src"], "lectures/assets/exam-3-sketch-grid.png")
        href = "lectures/05-squeeze-theorem.html"
        squeeze = read_page(site, href)
        key = href + "#the-squeeze-theorem"
        for number, name in [(1, "squeeze-bounds.png"), (2, "squeeze-oscillation.png")]:
            self.assertEqual(figure_for(squeeze[f"{key}::{number}"], "")["src"], "lectures/assets/" + name)

    @unittest.skipUnless((ROOT / "_site/lectures/exam-3-review.html").exists(), "Render notes first")
    def test_student_requests_through_course_handler(self):
        page = "lectures/exam-3-review.html"
        book = read_page(ROOT / "_site", page)
        self.enterContext(patch("course_index.corpus", return_value=book))
        self.enterContext(patch("course_index.index", return_value=Index(book)))
        self.enterContext(patch("app.passages", return_value={}))
        self.enterContext(patch("app.client"))
        self.enterContext(patch("app.responses.issue", return_value="offline"))
        self.enterContext(patch.dict(os.environ, CODE_HASH=hashlib.sha256(b"offline").hexdigest()))
        model = self.enterContext(patch("app.generate", side_effect=lambda q, section, *args, **kwargs: {
            "answer": "Use the labels in the notes. [1]", "sources": app.source_links([section], book)}))
        for question, filename in [("Can you draw problem 3(b)?", "exam-3-shadow.png"),
                                   ("Can you sketch problem 9(e)?", None),
                                   ("Can you sketch problem 9(b)?", None)]:
            with self.subTest(question=question):
                event = {"routeKey": "POST /ask", "headers": {"X-Class-Code": "offline"},
                         "body": json.dumps({"mode": "course", "page": page, "section": page, "question": question})}
                response = app.handler(event, None)
                self.assertEqual(response["statusCode"], 200)
                result = json.loads(response["body"])
                if filename:
                    self.assertEqual(result["figure"]["src"], "lectures/assets/" + filename)
                else:
                    self.assertNotIn("figure", result)
                if "9(e)" in question:
                    self.assertGreaterEqual(len(result["graph"]["segments"]), 2)
        section = page + "#from-a-formula-to-a-graph"
        history = [{"question": "Can you help with 9(e)?", "answer": "Start with the grid.", "section": section}]
        event["body"] = json.dumps(dict(mode="course", page=page, section=section, question="Can you draw that?",
                                        history=history))
        reply = app.handler(event, None)
        self.assertEqual(reply["statusCode"], 200)
        self.assertGreaterEqual(len(json.loads(reply["body"])["graph"]["segments"]), 2)
        event["body"] = json.dumps(dict(mode="course", page=page, section=section,
                                        question="Explain problem 9(e).", history=[]))
        model.side_effect = lambda *a, **kw: {"answer": "Here is the course figure.", "sources": [],
                                               "suggestedReading": app.source_links([section], book)[0]}
        uncited = json.loads(app.handler(event, None)["body"])
        self.assertEqual(uncited["sources"], [])
        self.assertEqual(uncited["figure"]["src"], "lectures/assets/exam-3-sketch-grid.png")

    def test_lecture_display_delimiters(self):
        for source in (ROOT / "lectures").glob("*.qmd"):
            with self.subTest(source=source.name):
                self.assertNotRegex(source.read_text(), re.compile(r"^\s*\$\s*$", re.MULTILINE),
                                    "Use $$ on its own line for display math.")

    @unittest.skipUnless(shutil.which("quarto") and (ROOT / "lectures/optimization.qmd").exists(),
                         "Course source and Quarto are required")
    def test_optimization_derivative_survives_render_and_index(self):
        source = (ROOT / "lectures/optimization.qmd").read_text()
        html = subprocess.run(["quarto", "pandoc", "-f", "markdown", "-t", "html5", "--mathjax", "--section-divs"],
                              input=source, text=True, capture_output=True, check=True).stdout
        parser = BookPage("lectures/optimization.html")
        parser.feed("<main><h1>Optimization</h1>" + html + "</main>")
        passage = build(parser.entries())["lectures/optimization.html#harder-problems::1"]["text"]
        self.assertIn(r"T'(x)=-\frac1{100}+\frac{x}{60\sqrt{x^2+40^2}}=0", passage)
        self.assertIn(r"\frac{x}{\sqrt{x^2+40^2}}=\frac35", passage)


if __name__ == "__main__":
    unittest.main()
