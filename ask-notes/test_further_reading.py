import gzip
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import app
from further_reading import reading_reply


class FurtherReadingTests(unittest.TestCase):
    def test_page_aware_recommendation_with_no_model_call(self):
        page = "lectures/14-chain-rule.html"
        fixture = Path(__file__).parent / "benchmark" / "corpus.json.gz"
        with gzip.open(fixture, "rt") as stream:
            book = json.load(stream)
        with patch.object(app.course_index, "corpus", return_value=book), patch.object(app, "generate") as model:
            _, result = app.course_reply("Where can I read more about this in Spivak?", {"page": page})
        self.assertEqual(result["sources"], [])
        self.assertEqual(len(result["furtherReading"]), 1)
        self.assertIn("chapter 10", result["furtherReading"][0]["title"])
        model.assert_not_called()

    def test_named_subject_and_book_take_priority(self):
        result = reading_reply("Which book should I read on the product rule?", "", "")
        self.assertTrue(result["furtherReading"][0]["url"].endswith(".pdf#page=6"))
        result = reading_reply("Which chapter in Spivak covers limits?", "Chain rule", "Derivatives")
        self.assertIn("chapter 5", result["furtherReading"][0]["title"])
        result = reading_reply("Which textbook should I read about topology?", "Chain rule", "Derivatives")
        self.assertNotIn("chapter", result["furtherReading"][1]["title"])
        result = reading_reply("What does Stewart say on page 40?", "", "")
        self.assertIn("paste the statement", result["answer"])
        self.assertEqual(len(result["furtherReading"]), 1)

    def test_ordinary_math_stays_with_tutor(self):
        for question in ("Can you help with problem 8?", "My textbook calls the height h. Is my equation right?",
                         "Where can I find the critical points of this function?"):
            self.assertIsNone(reading_reply(question, "", ""))
