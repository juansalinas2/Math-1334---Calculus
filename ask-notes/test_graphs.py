"""Check what a student's graph actually represents, independently of sample spacing."""

import math
import unittest

import graphs


class CalculusGraphs(unittest.TestCase):
    def plot(self, expression, domain=(-3, 3)):
        plot = graphs.from_expression(expression, x_range=list(domain))
        self.assertIsInstance(plot, dict, expression)
        self.assertTrue(plot["title"])
        self.assertTrue(plot["description"])
        self.assertEqual(list(plot["xRange"]), list(domain))
        self.assertLess(*plot["yRange"])
        self.assertTrue(plot["segments"])
        for segment in plot["segments"]:
            self.assertGreaterEqual(len(segment), 2)
            xs = [point[0] for point in segment]
            self.assertEqual(xs, sorted(xs))
            self.assertGreaterEqual(min(xs), domain[0] - 1e-8)
            self.assertLessEqual(max(xs), domain[1] + 1e-8)
            for x, y in segment:
                self.assertTrue(math.isfinite(x) and math.isfinite(y))
        return plot

    def check_samples(self, plot, function):
        for segment in plot["segments"]:
            for x, y in segment:
                expected = function(x)
                self.assertTrue(math.isclose(y, expected, rel_tol=0.002, abs_tol=0.002),
                                f"At x={x}, plotted {y} instead of {expected}")

    def check_break(self, plot, location):
        for segment in plot["segments"]:
            xs = [x for x, _ in segment]
            self.assertFalse(min(xs) < location < max(xs),
                             f"A line segment bridges the break at x={location}")

    def test_explicit_requests_and_questions_about_existing_graphs(self):
        for question in ["Can you sketch y = x^2?", "Plot f(x) = 1/(x-2)."]:
            with self.subTest(question=question):
                self.assertTrue(graphs.wants_graph(question))
                self.assertIsNotNone(graphs.from_question(question))
        for question in ["Why is the graph below the x-axis?",
                         "Please do not graph y = x^2. Just explain the derivative."]:
            with self.subTest(question=question):
                self.assertFalse(graphs.wants_graph(question))
        self.assertIsNone(graphs.from_question("Could you draw the graph for Example 3?"))

    def test_supported_functions_and_notation(self):
        for expression, function in [("x² - 1", lambda x: x*x - 1),
                                     (r"\frac{x^2}{2}", lambda x: x*x / 2),
                                     ("abs(x)", abs), ("sin(x)", math.sin),
                                     ("cos(x)", math.cos), ("exp(x)", math.exp)]:
            with self.subTest(expression=expression):
                self.check_samples(self.plot(expression, (-2, 2)), function)

    def test_square_root_has_no_negative_domain_points(self):
        plot = self.plot("sqrt(x)")
        for segment in plot["segments"]:
            self.assertTrue(all(x >= 0 for x, _ in segment))
        self.check_samples(plot, math.sqrt)

    def test_removable_discontinuity_gets_a_hole_and_no_vertical_asymptote(self):
        plot = self.plot("(x^2-1)/(x-1)")
        self.check_samples(plot, lambda x: x+1)
        markers = [(p["x"], p["y"]) for p in plot.get("points", []) if p.get("open")]
        self.assertIn((1, 2), markers)
        self.assertNotIn(1, plot.get("asymptotes", {}).get("vertical", []))
        self.check_break(plot, 1)

    def test_two_vertical_asymptotes_and_a_horizontal_asymptote(self):
        plot = self.plot("1/(x^2-1)")
        self.assertCountEqual(plot["asymptotes"]["vertical"], [-1, 1])
        self.assertIn(0, plot["asymptotes"]["horizontal"])
        for pole in [-1, 1]:
            self.check_break(plot, pole)
        self.check_samples(plot, lambda x: 1/(x*x - 1))

    def test_piecewise_inequalities_determine_open_and_closed_endpoints(self):
        for expression in ["x+1 for x<0; x^2 for x>=0",
                           r"\begin{cases}x+1 & x<0 \\ x^2 & x\ge0\end{cases}"]:
            with self.subTest(expression=expression):
                plot = self.plot(expression)
                points = [(p["x"], p["y"], bool(p.get("open"))) for p in plot["points"]]
                self.assertIn((0, 1, True), points)
                self.assertIn((0, 0, False), points)
                self.check_break(plot, 0)
                for segment in plot["segments"]:
                    for x, y in segment:
                        if x != 0:
                            expected = x+1 if x<0 else x*x
                            self.assertAlmostEqual(y, expected, delta=0.002)

    def test_unsupported_inputs_have_no_invented_graph(self):
        for expression in ["", "x^2 + y^2 = 1", "x + unknown"]:
            with self.subTest(expression=expression):
                self.assertIsNone(graphs.from_expression(expression))

    def test_distinguishes_named_targets_and_course_subparts(self):
        for question in ("Sketch 9(e).", "Sketch 9 e", "Sketch f(x) in problem 9(e)."):
            self.assertTrue(graphs.wants_graph(question))
            self.assertFalse(graphs.has_explicit_target(question))
            self.assertIsNone(graphs.from_question(question))
        for question in ("Sketch a circle", "Plot the 3D surface", "Graph the sine curve"):
            self.assertTrue(graphs.has_explicit_target(question))
            self.assertIsNone(graphs.from_question(question))
        self.assertFalse(graphs.wants_graph("Sketch the sign graph of the derivative."))
        for question in ("What does the graph of x² look like?", "Could you show me what y=sin(x) looks like?"):
            self.assertIsNotNone(graphs.from_question(question))

    def test_review_rational_curve_and_plot_bounds(self):
        graph = graphs.from_question(r"Plot f(x) = \frac{2x^2-3x+3}{x-1}.")
        self.assertEqual(graph["asymptotes"], {"vertical": [1], "slant": [{"slope": 2, "intercept": -1}]})
        self.assertEqual({(p["x"], p["y"], p["label"]) for p in graph["points"]},
                         {(0, -3, "Local maximum"), (2, 5, "Local minimum")})
        graph = graphs.from_question("Plot y = sin(x) on [-π,π].")
        self.assertEqual(graph["xRange"], [-math.pi, math.pi])
        self.assertIsNone(graphs.from_question("Plot y = sin(x) on an unspecified interval."))


if __name__ == "__main__":
    unittest.main()
