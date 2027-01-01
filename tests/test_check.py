import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from data_logic import main
from eval_check import check


class EvaluationCSV(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "case.csv"

    def run_check(self, content):
        data = content.encode("utf-8")
        self.path.write_bytes(data)
        result = check(self.path)
        self.assertEqual(self.path.read_bytes(), data)
        return result

    def test_text_labels(self):
        self.assertTrue(self.run_check("id,input,target\n001,a,NA\n002,b,007")["ok"])

    def test_multiline_and_bom(self):
        result = self.run_check('\ufeffinput,target\n"one,\ntwo",yes\nthree,  ')
        self.assertTrue(result["warnings"])
        self.assertEqual(result["findings"], [dict(code="blank_value", line=4, field="target")])

    def test_errors(self):
        for body, code in [
            ("input,target,target\nx,y,z", "duplicate_header"),
            ("input,answer\nx,y", "missing_column"),
            ("input,target\n", "no_samples"),
            ("input,target,\na,b,c", "blank_header"),
            ("input,target\na,b,c", "row_width"),
            ("input,target\na", "row_width"),
            ('input,target\na,"b\nc,d', "csv_parse_error"),
            ("input,target,id\na,b,", "blank_value"),
        ]:
            with self.subTest(body=body):
                self.assertEqual(self.run_check(body)["findings"][0]["code"], code)

    def test_cli(self):
        self.path.write_text("input,target,id\nsecret,x,123\nb,y,123")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main([str(self.path), "--eval-check"]), 1)
        self.assertNotIn("secret", output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["findings"],
                         [dict(code="duplicate_id", line=3, first_line=2)])

    def test_no_overwrite(self):
        self.path.write_text("input,target\na,b")
        dest = self.path.with_suffix(".json")
        args = [str(self.path), "--eval-check", "--report", str(dest)]
        self.assertEqual(main(args), 0)
        dest.write_text("keep")
        for flags in (args, args + ["--cleaned-output", str(dest)]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(flags)
            self.assertEqual(dest.read_text(), "keep")

    def test_existing_mode(self):
        self.path.write_text("x,y\na,b")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main([str(self.path)]), 0)
        self.assertEqual(json.loads(output.getvalue())["analysis"]["rows"], 1)
