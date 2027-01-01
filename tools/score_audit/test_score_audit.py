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
