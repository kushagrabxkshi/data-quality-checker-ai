import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from demo import run
from score_audit import records, summarize


def sample(value="C", target="x", epoch=1):
    return SimpleNamespace(id=1, epoch=epoch, error=None, scores={"match": SimpleNamespace(value=value)},
                           target=target, model_dump=lambda **kwargs: {"input":"private input","target":target})


class TestAudit(unittest.TestCase):
    def read(self, *samples):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "case.eval"
            log.touch()
            with patch("score_audit.read_eval_log_samples", return_value=samples):
                return records(log, "match")

    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(tmp)
        self.assertEqual(result["recorded"], {"A":[3,5],"B":[2,5],"leader":"A"})
        self.assertEqual(result["shared_nonblank"], {"A":[1,3],"B":[2,3],"leader":"B"})
        self.assertTrue(result["leader_changed"])

    def test_tie_can_hide_disagreement(self):
        a = self.read(sample(), sample(epoch=2, value="I"))
        b = self.read(sample(epoch=2), sample(value="I"))
        result = summarize(a, b)
        self.assertEqual(result["shared_nonblank"]["leader"], "tie")
        self.assertEqual(result["paired_counts"], {
            "both_correct": 0, "only_a": 1, "only_b": 1, "both_wrong": 0
        })
        self.assertNotIn("rows", result)
        self.assertEqual(summarize(a, b, show_ids=True)["rows"], [
            {"id": 1, "epoch": 1, "outcome": "only_a"},
            {"id": 1, "epoch": 2, "outcome": "only_b"},
        ])

    def test_details_exclude_changed_and_missing_rows_from_counts(self):
        a = {(1, 1): ("one", False, 1), ("1", 1): ("two", False, 0),
             (3, 1): ("x", True, 1), (4, 1): ("y", False, 1)}
        b = {**a, (4, 1): ("z", False, 0), (5, 1): ("a", False, 0)}
        result = summarize(a, b, show_ids=True)
        self.assertEqual([row["outcome"] for row in result["rows"]],
                         ["both_correct", "both_wrong", "blank_reference",
                          "input_choices_or_target_changed", "unpaired"])
        self.assertEqual(sum(result["paired_counts"].values()), 2)
        self.assertEqual(sum(result["excluded"].values()), 3)

    def test_changed(self):
        result = summarize(self.read(sample()), self.read(sample(target="y")))
        self.assertIsNone(result["shared_nonblank"])
        self.assertIsNone(result["leader_changed"])
        self.assertEqual(result["excluded"], {"input_choices_or_target_changed":1})

    def test_epochs(self):
        x = self.read(sample(), sample(epoch=2))
        self.assertEqual(summarize(x,self.read(sample()))["excluded"], {"unpaired":1})

    def test_blank(self):
        for target in [" ", [], ["yes",""]]:
            x = self.read(sample(target=target))
            self.assertEqual(summarize(x,x)["excluded"], {"blank_reference":1})

    def test_reject(self):
        for rows in [[], [sample(),sample()], [sample(value=1)], [sample(value="P")]]:
            with self.assertRaises(ValueError):
                self.read(*rows)

    def test_equal(self):
        x = self.read(sample(),sample(epoch=2,value="I"))
        result = summarize(x,x)
        self.assertEqual(result["shared_nonblank"]["leader"],"tie")
        self.assertFalse(result["leader_changed"])
        self.assertNotIn("private input",str(result))


if __name__ == "__main__":
    unittest.main()
