"""Unit tests for scripts/collect_openreview.py."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import collect_openreview as orv  # noqa: E402


class TestMatchingAndKeys(unittest.TestCase):
    def test_norm_title_ignores_case_punctuation_and_braces(self):
        self.assertEqual(
            orv.norm_title("{BaFCo}: A Document-Understanding Benchmark!"),
            "bafcoadocumentunderstandingbenchmark",
        )

    def test_surname_handles_both_name_formats(self):
        self.assertEqual(orv.surname("Sakhawat, Adib"), "sakhawat")
        self.assertEqual(orv.surname("Adib Sakhawat"), "sakhawat")

    def test_seen_exact_and_fuzzy_dedup(self):
        seen = orv.Seen()
        seen.add("Bangla Sentiment Analysis Using Transformer Models", "Jane Doe")
        self.assertTrue(seen.has("bangla sentiment analysis using transformer models!", "Other Author"))
        # 6 of 7 words with len > 2 shared (0.857 >= FUZZY 0.8) with matching first-author surname.
        self.assertTrue(seen.has("Bangla Sentiment Analysis Using Transformer Models in News", "Doe, Jane"))
        self.assertFalse(seen.has("Bangla Sentiment Analysis Using Transformer Models in News", "Someone Else"))

    def test_to_bibtex_deduplicates_keys_and_sets_entry_type(self):
        taken = set()
        rec = {
            "id": "abc123",
            "title": "Bangla Form Parsing",
            "authors": ["Jane Doe"],
            "venue": "arXiv",
            "year": 2026,
            "html": "https://arxiv.org/abs/2601.00001",
            "pdf": "https://arxiv.org/pdf/2601.00001",
            "abstract": "Short abstract.",
        }
        e1 = orv.to_bibtex(rec, taken)
        e2 = orv.to_bibtex(rec, taken)
        self.assertTrue(e1.startswith("@article{doe-2026-bangla,"))
        self.assertTrue(e2.startswith("@article{doe-2026-bangla-2,"))


if __name__ == "__main__":
    unittest.main()
