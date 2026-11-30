"""Exercise headings in the public HTML decide where embedded passages start."""
import unittest

from course_index import Index, build
from benchmark.run import read_corpus
from export import ROOT
from course_search import BookPage


class PassageBoundaries(unittest.TestCase):
    def test_inline_mentions_do_not_split_a_paragraph_or_renumber_later_exercises(self):
        page = "lectures/sample.html"
        parser = BookPage(page)
        parser.feed("""
            <main><h1>Calculus</h1><section id="examples"><h2>Exercises</h2>
            <p><strong>Example 4.</strong> Return to the cubic from Example 1. Classify its extrema.</p>
            <p>Solution: use the second derivative test.</p>
            <ul><li><strong>Example 5.</strong> Check the endpoints.</li></ul>
            </section></main>""")
        rows = list(parser.entries())
        book = build(rows)
        old = build([{key: value for key, value in row.items() if key != "exerciseStarts"} for row in rows])
        heading = page + "#examples"
        self.assertIn(heading + "::2", old)  # The historical plain-text index split at the mention.
        self.assertNotIn(heading + "::2", book)
        self.assertEqual(book[heading + "::3"], old[heading + "::3"])
        self.assertIn("from Example 1. Classify its extrema.", book[heading + "::1"]["text"])
        self.assertIn("Solution: use", book[heading + "::1"]["text"])
        self.assertNotIn("Example 5", book[heading + "::1"]["text"])

    @unittest.skipUnless((ROOT / "_site/lectures/section-4-3.html").is_file(), "Render the course first")
    def test_published_examples_keep_their_own_solution_and_figure(self):
        site = ROOT / "_site"
        page = "lectures/section-4-3.html"
        rates = "lectures/12-rates-of-change.html"
        rows = []
        for path in (page, rates):
            parser = BookPage(path, site)
            parser.feed((site / path).read_text())
            rows.extend(parser.entries())
        book = build(rows)
        index = Index(book)
        first = page + "#the-first-derivative-test::1"
        fourth = page + "#the-second-derivative-test::1"
        self.assertEqual(index.search("Walk me through Example 1", page, page)[0], [first])
        self.assertEqual(index.search("Walk me through Example 4", page, page)[0], [fourth])
        self.assertIn("(-1,20)", book[fourth]["text"])
        self.assertIn("(1,4)", book[fourth]["text"])
        figure = "lectures/assets/november-6-extrema.svg"
        if (site / figure).is_file():
            self.assertIn(figure, [item["src"] for item in book[fourth]["figures"]])
        self.assertNotIn(rates + "#practice::1", book)

    def test_followup_request_for_the_work_stays_on_the_numbered_exercise(self):
        section = "lectures/exam-3-review.html#products-and-powers"
        page = section.split("#")[0]
        index = Index(read_corpus())
        for followup in ("Can you show me the calculation?", "Please give me the whole problem.", "Is 1 right?"):
            self.assertEqual(index.search(followup, page, section, followup=True), ([section], ""))
        new_topic, _ = index.search("Can you show me the calculation for the chain rule?", page, section, followup=True)
        self.assertIn("chain-rule", new_topic[0])
