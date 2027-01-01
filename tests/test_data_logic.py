import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from data_logic import DataManager, main


class DataManagerTests(unittest.TestCase):
    def test_analysis_reports_missing_values_duplicates_and_types(self):
        manager = DataManager(
            io.StringIO("name,score\nAda,10\n,10\nAda,10\n")
        )

        # pandas 3 infers str for text where pandas 2 inferred object.
        name_type = str(manager.df["name"].dtype)
        self.assertIn(name_type, ("object", "str"))
        self.assertEqual(
            manager.analyze_issues(),
            {
                "missing": {"name": 1},
                "duplicates": 1,
                "types": {"name": name_type, "score": "int64"},
                "rows": 3,
                "cols": 2,
            },
        )

    def test_analysis_handles_bom_and_quoted_commas_in_csv(self):
        manager = DataManager(
            io.StringIO("\ufeffname,note\nAda,\"likes tea, coffee\"\n,ok\n")
        )

        self.assertEqual(manager.df.columns.tolist(), ["name", "note"])
        self.assertEqual(manager.df.loc[0, "note"], "likes tea, coffee")
        self.assertEqual(manager.analyze_issues()["missing"], {"name": 1})

    def test_cleaning_uses_provided_fill_values_and_drops_blank_duplicates(self):
        manager = DataManager(
            io.StringIO("name,score\nAda,\nAda,\n,\n")
        )

        cleaned = manager.clean_data(
            numeric_fill_value=7,
            text_fill_value="N/A",
        )

        self.assertEqual(cleaned.to_dict(orient="records"), [{"name": "Ada", "score": 7.0}])
        self.assertEqual(manager.original_shape, (3, 2))

    def test_cleaning_can_leave_missing_values_unfilled(self):
        manager = DataManager(io.StringIO("name,score\nAda,\n"))

        cleaned = manager.clean_data(numeric_fill_value=None, text_fill_value=None)

        self.assertEqual(int(cleaned["score"].isna().sum()), 1)


class CommandLineTests(unittest.TestCase):
    def test_cli_writes_json_report_and_cleaned_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            report = Path(directory) / "report.json"
            cleaned = Path(directory) / "cleaned.csv"
            source.write_text("name,score\nAda,\nAda,\n", encoding="utf-8")

            result = main(
                [
                    str(source),
                    "--report",
                    str(report),
                    "--cleaned-output",
                    str(cleaned),
                    "--numeric-fill",
                    "4",
                ]
            )

            data = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual(result, 0)
            self.assertEqual(data["analysis"]["duplicates"], 1)
            self.assertEqual(data["cleaning"]["rows_after"], 1)
            self.assertEqual(cleaned.read_text(encoding="utf-8"), "name,score\nAda,4.0\n")
            self.assertEqual(source.read_text(encoding="utf-8"), "name,score\nAda,\nAda,\n")

    def test_cli_refuses_to_overwrite_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.csv"
            source.write_text("name\nAda\n", encoding="utf-8")

            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main([str(source), "--cleaned-output", str(source)])

            self.assertEqual(error.exception.code, 2)
            self.assertEqual(source.read_text(encoding="utf-8"), "name\nAda\n")

    def test_cli_reports_empty_csv_without_writing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "empty.csv"
            report = Path(directory) / "report.json"
            source.write_text("", encoding="utf-8")

            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main([str(source), "--report", str(report)])

            self.assertEqual(error.exception.code, 2)
            self.assertFalse(report.exists())


if __name__ == "__main__":
    unittest.main()
