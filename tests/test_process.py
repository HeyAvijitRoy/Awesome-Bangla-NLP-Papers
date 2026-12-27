"""Unit tests for scripts/process.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import process  # noqa: E402


class TestGetField(unittest.TestCase):
    ENTRY = """@inproceedings{doe-2026-test,
    title = {{Bangla} Sentiment Analysis with {BERT}},
    author = "Doe, Jane and Smith, John",
    abstract = {A study of \\emph{nested {braces}} in Bangla text.},
    year = {2026}
}"""

    def test_braced_with_nested_braces(self):
        self.assertEqual(process.get_field(self.ENTRY, "title"), "{Bangla} Sentiment Analysis with {BERT}")
        self.assertIn("nested {braces}", process.get_field(self.ENTRY, "abstract"))

    def test_quoted_field(self):
        self.assertEqual(process.get_field(self.ENTRY, "author"), "Doe, Jane and Smith, John")

    def test_case_insensitive_field_name(self):
        self.assertEqual(process.get_field(self.ENTRY, "YEAR"), "2026")

    def test_missing_field_returns_empty(self):
        self.assertEqual(process.get_field(self.ENTRY, "doi"), "")


class TestRelevancePattern(unittest.TestCase):
    def test_matches_target_terms(self):
        for text in [
            "Bangla sentiment analysis",
            "Bengali NER benchmark",
            "Newspapers in Bangladesh",
            "Sylheti dialect corpus",
            "Chittagonian speech recognition",
            "বাংলা ভাষা প্রক্রিয়াকরণ",
        ]:
            with self.subTest(text=text):
                self.assertIsNotNone(process.PATTERN.search(process.plain(text)))

    def test_excludes_bare_bengal(self):
        for text in [
            "Cyclone prediction in the Bay of Bengal",
            "Coastal fisheries of West Bengal",
        ]:
            with self.subTest(text=text):
                self.assertIsNone(process.PATTERN.search(process.plain(text)))

    def test_plain_strips_latex_braces_and_commands(self):
        self.assertEqual(process.plain("{B}angla \\emph{NLP}"), "Bangla  NLP")


if __name__ == "__main__":
    unittest.main()
