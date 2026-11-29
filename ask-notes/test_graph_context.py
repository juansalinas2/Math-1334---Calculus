"""Exercise the same page, part and figure boundaries as a student graph request."""
import unittest

from benchmark.run import read_corpus
from course_index import Index
from export import ROOT
from graph_context import resolve
from graphs import from_expression
from test_figures import read_page


class CourseGraphContext(unittest.TestCase):
    exam = "lectures/exam-3-review.html"
    limits = "lectures/02-limits.html"

    @classmethod
    def setUpClass(cls):
        cls.book = read_corpus()
        cls.index = Index(cls.book)

    def ask(self, question, page=None, section=None, **kwargs):
        page = page or self.exam
        return resolve(self.book, page, section or page, question, index=self.index, **kwargs)

    def test_actual_exam_curve_preserves_its_formula_and_domain(self):
        for question in ("Sketch 9(e).", "Draw a graph for problem 9(e)."):
            graph = self.ask(question)
            self.assertEqual(graph, {"section": self.exam + "#from-a-formula-to-a-graph",
                                     "equation": r"y=\frac{2x^2-3x+3}{x-1}"})
            self.assertIsNotNone(from_expression(graph["equation"]))
        self.assertEqual(self.ask("Sketch 6(a).")["equation"], "y=(x-1)^2 on [0,2]")
        self.assertEqual(self.ask("Sketch 6(b).")["equation"], "y=(x-1)^2 on (0,2)")
        self.assertIn("clarification", self.ask("Graph problem 6."))
        hole = self.ask("Plot problem 10.")["equation"]
        self.assertEqual(hole, r"y=\frac{x^2-4}{x-2}")

    def test_standard_chart_route_and_distinct_targets(self):
        for part in ("9(c)", "9(d)", "1(a)"):
            self.assertTrue(self.ask("Sketch " + part + ".")["sign_chart"])
        for question in ("Sketch 9(b).", "Graph the tangent line for problem 9(e).",
                         "Plot the inverse function for problem 9(e)."):
            self.assertIn("clarification", self.ask(question))
        self.assertIn("clarification", self.ask("Sketch problem 9999."))
        self.assertIn("clarification", self.ask("Can you draw it?", section=self.limits))

    @unittest.skipUnless((ROOT / "_site/lectures/exam-3-review.html").is_file(), "Render notes first")
    def test_published_diagram_blank_grid_and_grouped_examples(self):
        book = {}
        for page in (self.exam, self.limits, "lectures/optimization.html"):
            book.update(read_page(ROOT / "_site", page))
        index = Index(book)
        def lookup(page, section, question):
            return resolve(book, page, section, question, index=index)

        shadow = lookup(self.exam, self.exam, "Can you draw problem 3(b)?")
        self.assertTrue(shadow["figure"]["src"].endswith("exam-3-shadow.png"))
        sketch = lookup(self.exam, self.exam, "Sketch 9(e).")
        self.assertIn("equation", sketch)
        self.assertNotIn("figure", sketch)
        group = self.limits + "#limits-and-function-values"
        self.assertIn("clarification", lookup(self.limits, group, "Plot this example."))
        self.assertTrue(lookup(self.limits, group, "Plot example 2.")["figure"]["src"].endswith("limit-value.png"))
        optimization = "lectures/optimization.html"
        pasture = lookup(optimization, optimization + "#optimization-problems", "Draw a graph for example 5.")
        self.assertIn("clarification", pasture)

    def test_multiple_functions_need_a_target(self):
        page = "lectures/a.html"
        part = page + "#ex"
        book = {page: {"title": "Notes", "href": page},
                part: {"title": "Example 1", "href": part, "text": r"Compare \(f(x)=x^2\) and \(g(x)=x^3\)."}}
        self.assertIn("clarification", resolve(book, page, part, "Show the graph."))
        self.assertEqual(resolve(book, page, part, "Plot g(x).")["equation"], "y=x^3")
        self.assertIn("clarification", resolve(book, page, part, "Plot h(x)."))
        self.assertIn("clarification", resolve(book, page, part, "Plot f(x) and h(x)."))
