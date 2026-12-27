"""Repository data integrity tests for curated JSON files and BibTeX keys."""

import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
BIB = ROOT / "bibtex" / "papers.bib"
EXTRA_BIB = ROOT / "bibtex" / "extra_papers.bib"
sys.path.insert(0, str(ROOT / "scripts"))
import merge  # noqa: E402
import build_site  # noqa: E402


def all_bib_keys() -> set[str]:
    keys = set()
    for path in (BIB, EXTRA_BIB):
        if path.exists():
            keys.update(re.findall(r"^@\w+\s*\{\s*([^,\s]+)\s*,", path.read_text(encoding="utf-8"), re.M))
    return keys


class TestCuratedDataIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bib_keys = all_bib_keys()
        cls.assertTrue_keys = len(cls.bib_keys) > 0

    def test_papers_bib_is_non_empty(self):
        self.assertTrue(self.assertTrue_keys, "No BibTeX keys found in bibtex/papers.bib")

    def test_extra_links_schema_and_keys(self):
        path = ROOT / "bibtex" / "extra_links.json"
        if not path.exists():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        for key, links in data.items():
            with self.subTest(key=key):
                self.assertIn(key, self.bib_keys, f"{key} not found in papers.bib")
                self.assertIsInstance(links, dict)
                for label, url in links.items():
                    self.assertIsInstance(label, str)
                    parsed = urlparse(url)
                    self.assertIn(parsed.scheme, ("http", "https"), f"Invalid URL for {key}.{label}: {url}")
                    self.assertTrue(parsed.netloc, f"Missing host in URL for {key}.{label}: {url}")

    def test_extra_authors_schema_and_keys(self):
        path = ROOT / "bibtex" / "extra_authors.json"
        if not path.exists():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        for key, authors in data.items():
            with self.subTest(key=key):
                self.assertIn(key, self.bib_keys, f"{key} not found in papers.bib")
                self.assertIsInstance(authors, list)
                self.assertTrue(all(isinstance(a, str) and a.strip() for a in authors))

    def test_overrides_schema_and_keys(self):
        path = ROOT / "results" / "overrides.json"
        if not path.exists():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        valid_fields = set(merge.OVERRIDE_FIELDS) | {"note"}
        for key, ov in data.items():
            with self.subTest(key=key):
                self.assertIn(key, self.bib_keys, f"{key} not found in papers.bib")
                self.assertIsInstance(ov, dict)
                unknown = set(ov) - valid_fields
                self.assertEqual(unknown, set(), f"Unknown override fields for {key}: {unknown}")
                if "centrality" in ov:
                    self.assertIn(ov["centrality"], merge.CENTRALITY_LEVELS)
                if "task" in ov:
                    self.assertIn(ov["task"], build_site.TASK_NAMES)
                if "modality" in ov:
                    self.assertIn(ov["modality"], build_site.MODALITY_NAMES)
                if "contributions" in ov:
                    self.assertIsInstance(ov["contributions"], list)
                    for c in ov["contributions"]:
                        self.assertIn(c, merge.CONTRIBS)

    def test_build_site_arxiv_linking_uses_extra_links(self):
        # Extract arXiv IDs the same way build_resources() does without writing to site/.
        paper = {
            "k": "anon-2026-bafco",
            "t": "BaFCo",
            "u": "https://doi.org/10.1007/978-3-032-37335-9_22",
            "pdf": "",
            "extra": {"arxiv": "https://arxiv.org/abs/2607.05614"},
        }
        matched = []
        for u in (paper["u"], paper.get("pdf", ""), *(paper.get("extra") or {}).values()):
            m = build_site.ARXIV.search(u or "")
            if m:
                matched.append(m.group(1))
        self.assertEqual(matched, ["2607.05614"])


if __name__ == "__main__":
    unittest.main()
