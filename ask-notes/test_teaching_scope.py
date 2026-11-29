"""Exercise the student-facing route and inspect the single request sent to inference."""
import json
import unittest
from unittest.mock import Mock, patch

import app
import course_index
from benchmark.run import read_corpus


class TeachingScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = read_corpus()
        cls.index = course_index.Index(cls.book)
        cls.page = "lectures/exam-3-review.html"
        cls.box = cls.page + "#optimization-folding-a-box"

    def setUp(self):
        self.enterContext(patch.object(course_index, "corpus", return_value=self.book))
        self.enterContext(patch.object(course_index, "index", return_value=self.index))
        self.enterContext(patch.object(app, "reserve_request", return_value="test-month"))
        self.enterContext(patch.object(app, "settle_request"))
        self.model = Mock()
        self.model.converse.return_value = {"stopReason": "end_turn", "output": {
            "message": {"content": [{"text": "Test response [1]"}]}}}
        self.enterContext(patch.object(app, "client", return_value=self.model))
        self.previous = {"question": "How do I start?", "answer": "Label the sides after making the cuts.",
                         "section": self.box}

    def ask(self, question, **payload):
        self.model.reset_mock()
        request = dict(page=self.page, section=self.box, view=self.box,
                       previousView=self.box, history=[self.previous])
        key, _ = app.course_reply(question, {**request, **payload})
        self.model.converse.assert_called_once()
        call = self.model.converse.call_args.kwargs
        return (key, json.loads(call["messages"][0]["content"][0]["text"]),
                call["system"][0]["text"], call["inferenceConfig"]["maxTokens"])

    def test_checking_work_and_trying_another_method_stay_on_the_exercise(self):
        for question in ("Can I instead take the derivative of the expanded product?",
                         "Rather than expand, can I use the product rule?",
                         "I think height is x, so width is 12-x. What did I miss?"):
            with self.subTest(question=question):
                key, prompt, _, limit = self.ask(question)
                self.assertEqual(key, self.box)
                self.assertIn("verdict", prompt["task"])
                self.assertEqual(limit, app.MAX_OUTPUT)
        key, *_ = self.ask("When can I use the squeeze theorem?")
        self.assertNotEqual(key, self.box)

    def test_level_of_help_matches_the_requested_scope(self):
        for phrase in ("without giving away the answer", "but don't solve it for me"):
            with self.subTest(phrase=phrase):
                key, _, system, limit = self.ask("Walk me through this " + phrase)
                self.assertEqual((key, system, limit), (self.box, app.HINT_INSTRUCTIONS, app.MAX_OUTPUT))
        key, prompt, _, limit = self.ask("I only want you to walk me through the first step.")
        self.assertEqual((key, limit), (self.box, app.MAX_OUTPUT))
        self.assertIn("only the requested step", prompt["task"])
        key, prompt, _, limit = self.ask("That hint didn't help.")
        self.assertEqual((key, limit), (self.box, app.MAX_OUTPUT))
        self.assertEqual(prompt["recent_exchange"], [self.previous])
        self.assertIn("different representation", prompt["task"])
        key, prompt, _, limit = self.ask("Show me the full solution for part (a).")
        self.assertEqual((key, limit), (self.box, app.MAX_WORKED_OUTPUT))
        self.assertIn("complete worked answer", prompt["task"])
        self.assertNotIn("(b)", prompt["requested_part"])

    def test_embedded_reference_and_stale_thread_on_navigation(self):
        foreign = "lectures/related-rates.html#cube"
        old = {"question": "Help with the cube", "answer": "Label its side length.", "section": foreign}
        moved = dict(previousView=foreign, history=[old])
        for question in ("In 8(a) I got x for the height.", "Attempting 8(a), I got x for the height."):
            with self.subTest(question=question):
                key, prompt, *_ = self.ask(question, section=self.page, view=self.page, **moved)
                self.assertEqual(key, self.box)
                self.assertEqual(prompt["recent_exchange"], [])
                self.assertTrue(prompt["requested_part"].startswith("(a)"))
        key, prompt, *_ = self.ask("Is my height right?", **moved)
        self.assertEqual(key, self.box)
        self.assertEqual(prompt["recent_exchange"], [])
        key, prompt, *_ = self.ask("Can you explain your previous answer?", **moved)
        self.assertEqual(key, foreign)
        self.assertEqual(prompt["recent_exchange"], [old])

    def test_request_for_a_chart_is_delivered_within_the_requested_scope(self):
        key, prompt, instructions, limit = self.ask("Can you show a sign chart for 8(b)?")
        self.assertEqual((key, instructions, limit), (self.box, app.INSTRUCTIONS, app.MAX_OUTPUT))
        self.assertTrue(prompt["requested_part"].startswith("(b)"))
        self.assertIn("give the labeled entries", prompt["visual_guidance"])
        _, prompt, instructions, _ = self.ask("Just a hint for 8(b): can I use a sign chart?")
        self.assertEqual(instructions, app.HINT_INSTRUCTIONS)
        self.assertIn("visual_guidance", prompt)

    def test_worked_notation_is_separate_from_the_statement_and_student_labels(self):
        question = "I marked the height h on my sketch. What length should I label next?"
        statement = "A ladder leans against a wall. Figure from the notes: A right triangle."
        solution = "Let x be the height and y be the distance from the wall."
        for marker in ("Show solution", "Worked solution"):
            with self.subTest(marker=marker):
                book = {"lad": {"title": "Exercise 1", "text": f"{statement} {marker} {solution}",
                                "href": self.box}}
                app.generate(question, "lad", ["lad"], book=book)
                call = self.model.converse.call_args.kwargs
                prompt = json.loads(call["messages"][0]["content"][0]["text"])
                self.assertEqual(prompt["passages"][0]["text"], statement)
                self.assertNotIn("worked_solution", prompt["passages"][0])
                self.assertEqual(prompt["student_variable_definitions"], "I marked the height h on my sketch.")
                self.assertEqual(prompt["question"], question)
                self.assertIn("student's own labels", prompt["visual_guidance"])
                app.generate("What length should I label next?", "lad", ["lad"], book=book)
                prompt = json.loads(self.model.converse.call_args.kwargs["messages"][0]["content"][0]["text"])
                self.assertEqual(prompt["passages"][0]["worked_solution"], solution)
                self.assertNotIn("student_variable_definitions", prompt)
        merged = f"{statement} Show solution {solution} Example 2. Worked solution Use another variable."
        book["lad"]["text"] = merged
        app.generate(question, "lad", ["lad"], book=book)
        prompt = json.loads(self.model.converse.call_args.kwargs["messages"][0]["content"][0]["text"])
        self.assertNotIn("worked_solution", prompt["passages"][0])
        self.assertEqual(prompt["passages"][0]["text"], merged)

    def test_same_exercise_followup_can_reuse_or_replace_a_variable_definition(self):
        old = dict(self.previous, question="I wrote W on my graph for the entire width. Is that okay?")
        key, prompt, *_ = self.ask("Is that a sufficient justification?", history=[old])
        self.assertEqual(key, self.box)
        self.assertEqual(prompt["student_variable_definitions"], old["question"].split(".")[0] + ".")
        self.assertIn("verdict", prompt["task"])
        definition = "My W is half of the base."
        _, prompt, *_ = self.ask(definition + " Is my reasoning sufficient?", history=[old])
        self.assertEqual(prompt["student_variable_definitions"], definition)
        self.assertEqual(app.student_notation("Is that right?", [old], "another-exercise"), "")
        self.assertEqual(app.student_notation("I wrote 2x+2. Is this correct?"), "")

    def test_graph_fallback_uses_an_exact_authored_example_and_protects_hints(self):
        description = "The graph rises to the marked point, then falls."
        row = dict(self.book[self.box], text="Example 8. Read the graph from left to right. "
                   "Figure from the notes: " + description,
                   figures=[dict(src="lectures/assets/curve.svg", alt=description, part="")])
        book = {**self.book, self.box: row}
        self.enterContext(patch.object(course_index, "corpus", return_value=book))
        self.enterContext(patch.object(course_index, "index", return_value=course_index.Index(book)))
        self.model.converse.return_value["stopReason"] = "max_tokens"
        request = dict(page=self.page, section=self.box, view=self.box)
        _, answer = app.course_reply("Show me the graph for problem 8.", request)
        self.assertIn("From the course notes", answer["answer"])
        self.assertIn("Read the graph from left to right.", answer["answer"])
        self.assertIn(description, answer["answer"])
        self.assertEqual(answer["sources"][0]["href"], self.box)
        _, hint = app.course_reply("Just a hint about the graph for problem 8.", request)
        self.assertNotIn(description, hint["answer"])
        self.assertEqual(hint["sources"], [])
        self.assertNotIn("suggestedReading", hint)
        row["figures"] = []
        _, without_figure = app.course_reply("Show me the graph for problem 8.", request)
        self.assertNotIn("From the course notes", without_figure["answer"])


if __name__ == "__main__":
    unittest.main()
