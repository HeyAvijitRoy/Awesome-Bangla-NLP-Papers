"""Integration regressions for the identity-aware generated website."""
import json
import sys
import tempfile
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from author_identity import author_ids, resolve

O1 = "0000-0000-0000-0001"
O2 = "0000-0000-0000-001X"
import build_pages
import build_stats


class AuthorViewTests(unittest.TestCase):
    def setUp(self):
        self.papers = [
            {"k": "a", "a": ["Same Name", "Partner One"], "y": 2024, "task": "speech"},
            {"k": "b", "a": ["Same Name", "Partner One"], "y": 2025, "task": "speech"},
            {"k": "c", "a": ["Same Name", "Partner Two"], "y": 2024, "task": "speech"},
            {"k": "d", "a": ["Same Name", "Partner Two"], "y": 2025, "task": "speech"},
        ]
        metadata = {}
        for p, author, co in zip(self.papers, ["A1", "A1", "A2", "A2"], ["A3", "A3", "A4", "A4"]):
            metadata[p["k"]] = {"authorships": [{"name": p["a"][0], "id": author, "orcid": O1 if author == "A1" else O2},
                                                 {"name": p["a"][1], "id": co}]}
        self.profiles, self.aliases = resolve(self.papers, metadata)
        self.A, self.co = defaultdict(list), defaultdict(Counter)
        for p in self.papers:
            for a in author_ids(p):
                self.A[a].append(p)
                for b in author_ids(p):
                    if a != b:
                        self.co[a][b] += 1

    def test_graph_no_false_homonym_connection(self):
        data = build_pages.people_data(self.A, self.co, self.profiles, self.aliases)
        nodes = data["nodes"]
        self.assertEqual(len(nodes), 4)
        self.assertEqual(sum(node[0] == "Same Name" for node in nodes), 2)
        edges = {frozenset((nodes[a][1], nodes[b][1])): n for a, b, n in data["edges"]}
        self.assertEqual(edges, {
            frozenset(("id-orcid-0000-0000-0000-0001", "partner-one")): 2,
            frozenset(("id-orcid-0000-0000-0000-001x", "partner-two")): 2,
        })
        json.dumps(data, allow_nan=False)

    def test_empty_and_single_node_layout(self):
        self.assertEqual(build_pages.people_data({}, defaultdict(Counter))["nodes"], [])
        p = {"k": "solo", "a": ["Solo"], "ai": ["solo"], "y": 2024, "task": "speech"}
        data = build_pages.people_data({"solo": [p, p]}, defaultdict(Counter))
        self.assertEqual(data["nodes"][0][-2:], [0.0, 0.0])
        json.dumps(data, allow_nan=False)

    def test_top_authors_preserve_display_names_and_separate_counts(self):
        html, rows = build_stats.top_authors(self.papers, 2026)
        selected = [r for r in rows if r["author"] == "Same Name"]
        self.assertEqual({r["id"] for r in selected}, {"id-orcid-0000-0000-0000-0001", "id-orcid-0000-0000-0000-001x"})
        self.assertEqual([r["papers"] for r in selected], [2, 2])
        self.assertIn("author/id-orcid-0000-0000-0000-0001.html", html)
        self.assertIn("author/id-orcid-0000-0000-0000-001x.html", html)

    def test_shared_card_subtitle_disambiguates_identified_names(self):
        summary = "2 Bangla NLP papers in 2025"
        a = build_pages.profile_card_subtitle({"orcid": "0000-0000-0000-0001", "openalex": ["A1"]}, summary)
        b = build_pages.profile_card_subtitle({"orcid": "0000-0000-0000-001X", "openalex": ["A2"]}, summary)
        self.assertNotEqual(a, b)
        self.assertTrue(a.startswith("ORCID 0000-0000-0000-0001"))
        self.assertTrue(b.startswith("ORCID 0000-0000-0000-001X"))
        self.assertEqual(build_pages.profile_card_subtitle({"openalex": ["A1"]}, summary), "OpenAlex A1 · " + summary)
        self.assertEqual(build_pages.profile_card_subtitle({}, summary), summary)

    def test_legacy_urls_redirect_only_when_unambiguous(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "author").mkdir()
            with patch.object(build_pages, "SITE", root):
                build_pages.legacy_pages({**self.aliases, "old-partner": ["partner-one"]}, self.profiles, self.A)
            ambiguous = (root / "author" / "same-name.html").read_text()
            self.assertNotIn("http-equiv", ambiguous)
            self.assertIn("id-orcid-0000-0000-0000-0001.html", ambiguous)
            self.assertIn("id-orcid-0000-0000-0000-001x.html", ambiguous)
            self.assertFalse((root / "author" / "partner-one.html").exists())
            self.assertIn("partner-one", self.A)
            single = (root / "author" / "old-partner.html").read_text()
            self.assertIn('http-equiv="refresh"', single)
            self.assertIn("partner-one.html", single)


if __name__ == "__main__":
    unittest.main()
