"""Check the evidence and requested scope of real student requests before inference."""
import json
import unittest
from unittest.mock import Mock, patch

import app
import course_index
from benchmark.run import read_corpus


class WorkedSubparts(unittest.TestCase):
    page = "lectures/exam-3-review.html"
    problem = page + "#products-and-powers"

    @classmethod
    def setUpClass(cls):
        cls.book = read_corpus()
        cls.index = course_index.Index(cls.book)

    def setUp(self):
        self.enterContext(patch.object(course_index, "corpus", return_value=self.book))
        self.enterContext(patch.object(course_index, "index", return_value=self.index))
        self.enterContext(patch.object(app, "reserve_request", return_value="month"))
        self.enterContext(patch.object(app, "settle_request"))
        self.model = Mock()
        self.model.converse.return_value = {"stopReason": "end_turn", "output": {
            "message": {"content": [{"text": "Fixture reply. [1]"}]}}}
        self.enterContext(patch.object(app, "client", return_value=self.model))

    def ask(self, question, history=()):
        self.model.reset_mock()
        _, result = app.course_reply(question, dict(page=self.page, section=self.problem, view=self.problem,
                                                     previousView=self.problem, history=list(history)))
        self.model.converse.assert_called_once()
        call = self.model.converse.call_args.kwargs
        return result, json.loads(call["messages"][0]["content"][0]["text"]), call

    def test_direct_answer_to_a_problem_without_a_printed_solution(self):
        result, prompt, call = self.ask("Can you solve 12(a)?")
        self.assertEqual(result["answerFocus"], {
            "title": app.source_links([self.problem], self.book)[0]["title"], "href": self.problem, "part": "a"})
        self.assertEqual(call["inferenceConfig"]["maxTokens"], app.MAX_WORKED_OUTPUT)
        self.assertIn("derive the result", prompt["task"])
        target = prompt["passages"][0]
        self.assertIn("Show any change of form", target["text"])
        self.assertIn(r"\lim_{x\to\infty}x\ln", target["text"])
        self.assertNotIn(r"\cos x", target["text"])
        self.assertNotIn("(c)", target["text"])
        self.assertNotIn("worked_solution", target)
        self.model.converse.return_value["output"]["message"]["content"][0]["text"] = "CLARIFY"
        result, _, _ = self.ask("Can you solve 12(a)?")
        self.assertNotIn("answerFocus", result)

    def test_exact_followup_retains_the_part_and_a_new_part_overrides_it(self):
        old = dict(question="Hint for 12(a)?", answer="Identify the product form.", section=self.problem)
        for question in ("Can you solve it?", "Is my answer right?"):
            result, prompt, _ = self.ask(question, [old])
            self.assertEqual(result["answerFocus"]["part"], "a")
            self.assertNotIn("(b)", prompt["passages"][0]["text"])
        result, prompt, _ = self.ask("Now can you solve 12(b)?", [old])
        self.assertEqual(result["answerFocus"]["part"], "b")
        self.assertNotIn("(a)", prompt["passages"][0]["text"])
        self.assertIn(r"\to0}", prompt["passages"][0]["text"])
        self.assertIn(r"0^+", prompt["passages"][1]["text"])
        for question in ("Compute x^(1/x).", "Solve the whole problem.", "Now the other part, please."):
            self.assertEqual(app.previous_part(question, [old], self.problem, None), "")
        self.assertEqual(app.previous_part("Can you solve it?", [old], "another-exercise", None), "")

    def test_shared_givens_dependencies_and_inline_question_are_preserved(self):
        passage = "Start with a rectangle. (a) Define W. (b) Count the corners. (c) Use part (a) to find its area."
        self.assertEqual(app.scoped_passage(passage, "c"),
                         "Start with a rectangle. (a) Define W. (c) Use part (a) to find its area.")
        inline = "How fast are (a) the foot and (b) the top moving?"
        self.assertEqual(app.scoped_passage(inline, "a"), inline)
        book = {"exercise": {"title": "Example", "text":
                "A common stem. (a) Find U. (b) Find V. Show solution (a) First method. (b) Second method."}}
        app.generate("Show the answer for part (b).", "exercise", ["exercise"], book=book, part="b")
        content = self.model.converse.call_args.kwargs["messages"][0]["content"][0]["text"]
        excerpt = json.loads(content)["passages"][0]
        self.assertEqual(excerpt["text"], "A common stem. (b) Find V.")
        self.assertEqual(excerpt["worked_solution"], "(b) Second method.")
