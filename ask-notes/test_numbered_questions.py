"""Replay student requests against the archived public course index, without AWS."""
import gzip
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import app
import course_index
import deploy


class NumberedQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        corpus = Path(__file__).parent / "benchmark/results/course-nov29.json.gz"
        with gzip.open(corpus, "rt") as source:
            cls.book = json.load(source)
        cls.index = course_index.Index(cls.book)

    def test_release_probe_rejects_the_right_page_but_wrong_part(self):
        with patch.object(deploy, "post") as post:
            key = "lectures/exam-3-review.html#products-and-powers"
            result = {"section": key, "answerFocus": {"href": key, "part": "a"}}
            post.return_value = result
            self.assertEqual(deploy.verify_numbered_solution("endpoint", "test"), result)
            result["answerFocus"]["part"] = "b"
            with self.assertRaisesRegex(SystemExit, "12\\(a\\)"):
                deploy.verify_numbered_solution("endpoint", "test")

    def test_solution_language_preserves_the_exam_exercise_and_part(self):
        page = "lectures/exam-3-review.html"
        exercise = page + "#products-and-powers"
        for question in ("solution to problem 12 a", "solution to problem 12 a please",
                         "I want the solution to 12(a).", "solution to 12 a",
                         "What's the answer to 12a?"):
            with self.subTest(question=question):
                reference = course_index.problem_reference(question)
                self.assertEqual((reference.number, reference.part), (12, "a"))
                self.assertEqual(self.index.search(question, page, page), ([exercise], ""))
        self.assertEqual(self.index.search("solution to 12", page, page), ([exercise], ""))
        for question in ("the solution to 12a + 1", "Is the answer to 12 a positive integer?",
                         "What's the solution to 12(x) divided by 3?", "an answer to 12.5"):
            self.assertIsNone(course_index.problem_reference(question), question)

    def test_real_number_twelve_elsewhere_must_not_acquire_exam_subparts(self):
        page = "lectures/13-trigonometric-derivatives.html"
        key = page + "#second-derivatives-and-tangent-slopes::2"
        self.assertEqual(self.index.search("solution to 12", page, page), ([key], ""))
        for question in ("solution to problem 12 a", "solution to 12(a)"):
            hits, message = self.index.search(question, page, page)
            self.assertEqual(hits, [])
            self.assertIn("Example 12", message)
            self.assertIn("no labeled parts", message)

    def test_followup_retains_exercise_then_switches_to_the_new_review(self):
        exam3 = "lectures/exam-3-review.html"
        exam2 = "lectures/exam-2-review.html"
        self.enterContext(patch.object(course_index, "corpus", return_value=self.book))
        self.enterContext(patch.object(course_index, "index", return_value=self.index))
        model = self.enterContext(patch.object(app, "generate", return_value={"answer": "Test", "sources": []}))
        history = []
        for question, page, expected, part in (
            ("solution to problem 12 a", exam3, exam3 + "#products-and-powers", "a"),
            ("And the solution to (b)?", exam3, exam3 + "#products-and-powers", "b"),
            ("Answer to 8(a)?", exam3, exam3 + "#optimization-folding-a-box", "a"),
            ("Answer to 8(a)?", exam2, exam2 + "#implicit-differentiation", "a"),
        ):
            with self.subTest(question=question, page=page):
                key, _ = app.course_reply(question, dict(page=page, view=page, section=page, history=history))
                self.assertEqual(key, expected)
                self.assertEqual(model.call_args.args[5], part)
                self.assertTrue(all(turn["section"] == key for turn in model.call_args.args[3]))
                history = [dict(question=question, answer="Test", section=key)]
