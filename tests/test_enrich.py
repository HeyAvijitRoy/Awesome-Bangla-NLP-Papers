"""Regression tests for OpenAlex title matching in Bengali and English."""
import sys
import unittest
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from enrich import same, words


class TitleMatchingTests(unittest.TestCase):
    def work(self, title, year=2026):
        return {"display_name": title, "publication_year": year}

    def test_bangla_only_title(self):
        title = "বাংলা ভাষার প্রক্রিয়াকরণ"
        self.assertEqual(words(title), title.split())
        self.assertTrue(same(title, 2026, self.work(title)))

    def test_canonical_unicode_equivalence(self):
        title = "বাংলা ভাষায় গবেষণা"
        self.assertTrue(same(title, 2026, self.work(unicodedata.normalize("NFD", title))))

    def test_mixed_language_title_does_not_match_unrelated_bangla(self):
        self.assertFalse(same("NLP বাংলা সংবাদ বিশ্লেষণ", 2026,
                              self.work("NLP বাংলা কবিতা রচনা")))

    def test_bangla_vowel_signs_are_not_discarded(self):
        self.assertNotEqual(words("কল"), words("কাল"))
        self.assertFalse(same("কল", 2026, self.work("কাল")))

    def test_latin_accents_and_punctuation(self):
        self.assertEqual(words("Café: NLP, 2026"), ["cafe", "nlp", "2026"])
        self.assertTrue(same("Café NLP", 2026, self.work("Cafe NLP")))
        self.assertFalse(same("Café NLP", 2026, self.work("Cafe NLP", 2022)))

    def test_empty_title_is_not_a_match(self):
        self.assertFalse(same("", 2026, self.work("")))


if __name__ == "__main__":
    unittest.main()
