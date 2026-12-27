"""Unit tests for scripts/merge.py soft voting and human overrides."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import merge  # noqa: E402


def make_model_rec(key: str, model: str, cen_probs: dict, task: str, task_probs: dict, fits: float = 0.9, tool: float = 0.1):
    return {
        "key": key,
        "title": "Sample Bangla NLP Paper",
        "year": "2026",
        "url": "https://example.com/paper",
        "has_abstract": True,
        "model": model,
        "answers": {
            "bangla_centrality": {"probabilities": cen_probs, "score": 3},
            "task_fits": {"noul": fits},
            "task": {"choice": task, "probabilities": task_probs},
            "modality": {"probabilities": {"text": 0.95, "multimodal": 0.05}},
            "contrib_dataset": {"noul": 0.9},
            "contrib_method": {"noul": 0.5},  # soft contrib -> note, not review
            "contrib_evaluation": {"noul": 0.1},
            "contrib_survey": {"noul": 0.05},
            "contrib_shared_task": {"noul": 0.05},
            "contrib_tool": {"noul": tool},
        },
    }


class TestMergeAndOverrides(unittest.TestCase):
    def setUp(self):
        self.m1 = make_model_rec(
            "doe-2026-sample", "model-a",
            {"0": 0.0, "1": 0.0, "2": 0.1, "3": 0.9},
            "speech", {"speech": 0.8, "ocr_handwriting": 0.2},
            tool=0.5,
        )
        self.m2 = make_model_rec(
            "doe-2026-sample", "model-b",
            {"0": 0.0, "1": 0.0, "2": 0.2, "3": 0.8},
            "speech", {"speech": 0.6, "ocr_handwriting": 0.4},
            tool=0.5,
        )

    def test_merge_averages_probs_and_flags_hard_contrib_only(self):
        rec = merge.merge_paper("doe-2026-sample", {"m1": self.m1, "m2": self.m2})
        self.assertEqual(rec["labels"]["centrality"], "primary")
        self.assertEqual(rec["labels"]["task"], "speech")
        self.assertTrue(rec["include"])
        self.assertIn("contribution tool unsure (0.50)", rec["review"])
        self.assertIn("contribution method unsure (0.50)", rec["notes"])

    def test_apply_overrides_updates_labels_and_preserves_raw_votes(self):
        rec = merge.merge_paper("doe-2026-sample", {"m1": self.m1, "m2": self.m2})
        rec["review"].append("task unsure (speech 0.40)")
        raw_votes = dict(rec["votes"]["task"])
        raw_task_probs = dict(rec["probabilities"]["task"])

        overrides = {
            "doe-2026-sample": {
                "centrality": "passing",
                "task": "ocr_handwriting",
                "note": "Verified against paper abstract",
            }
        }
        updated = merge.apply_overrides(rec, overrides)
        self.assertEqual(updated["labels"]["task"], "ocr_handwriting")
        self.assertEqual(updated["labels"]["centrality"], "passing")
        self.assertFalse(updated["include"])
        self.assertEqual(updated["overridden"], {"centrality": "passing", "task": "ocr_handwriting"})
        self.assertEqual(updated["override_note"], "Verified against paper abstract")
        self.assertEqual(updated["votes"]["task"], raw_votes)
        self.assertEqual(updated["probabilities"]["task"], raw_task_probs)
        self.assertFalse(any(r.startswith("task ") for r in updated["review"]))
        self.assertIn("contribution tool unsure (0.50)", updated["review"])


if __name__ == "__main__":
    unittest.main()
