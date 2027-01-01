import argparse
import json
from pathlib import Path
from typing import IO, Any

import pandas as pd


class DataManager:
    def __init__(self, file: str | Path | IO[Any]):
        self.df = pd.read_csv(file)
        self.original_shape = self.df.shape

    def analyze_issues(self) -> dict[str, object]:
        missing = self.df.isna().sum()
        missing = missing[missing > 0]
        types = self.df.dtypes.astype(str)

        return {
            "missing": {str(column): int(count) for column, count in missing.items()},
            "duplicates": int(self.df.duplicated().sum()),
            "types": {str(column): str(dtype) for column, dtype in types.items()},
            "rows": int(self.df.shape[0]),
            "cols": int(self.df.shape[1]),
        }

    def clean_data(
        self,
        *,
        drop_empty_rows: bool = True,
        drop_duplicates: bool = True,
        numeric_fill_value: object = 0,
        text_fill_value: object = "Unknown",
    ) -> pd.DataFrame:
        if drop_empty_rows:
            self.df.dropna(how="all", inplace=True)

        if drop_duplicates:
            self.df.drop_duplicates(inplace=True)

        numeric_columns = self.df.select_dtypes(include=["number"]).columns
        if numeric_fill_value is not None:
            self.df[numeric_columns] = self.df[numeric_columns].fillna(numeric_fill_value)

        text_columns = self.df.select_dtypes(include=["object", "string"]).columns
        if text_fill_value is not None:
            self.df[text_columns] = self.df[text_columns].fillna(text_fill_value)

        return self.df

    def get_summary_stats(self) -> str:
        return self.df.describe().to_string()


def _same_path(first: Path, second: Path) -> bool:
    return first.resolve() == second.resolve()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect a CSV file and optionally write a cleaned copy."
    )
    parser.add_argument("csv_file", type=Path, help="CSV file to inspect")
    parser.add_argument(
        "--report",
        type=Path,
        help="write the JSON report to this path instead of standard output",
    )
    parser.add_argument(
        "--cleaned-output",
        type=Path,
        help="write a cleaned CSV copy; the source file is never overwritten",
    )
    parser.add_argument(
        "--numeric-fill",
        default="0",
        help="value used for missing numeric cells when cleaning (default: 0)",
    )
    parser.add_argument(
        "--text-fill",
        default="Unknown",
        help="value used for missing text cells when cleaning (default: Unknown)",
    )
    parser.add_argument(
        "--eval-check", action="store_true",
        help="check single-answer input,target CSVs without cleaning or inferring types",
    )
    args = parser.parse_args(argv)
    if args.eval_check and args.cleaned_output is not None:
        parser.error("--eval-check is read-only and cannot be combined with --cleaned-output")

    for output_path in (args.report, args.cleaned_output):
        if output_path is not None and _same_path(args.csv_file, output_path):
            parser.error("output paths must not overwrite the source CSV")
    if (
        args.report is not None
        and args.cleaned_output is not None
        and _same_path(args.report, args.cleaned_output)
    ):
        parser.error("--report and --cleaned-output must use different paths")

    try:
        if args.eval_check:
            from eval_check import check

            result = check(args.csv_file)
            output = json.dumps(result, indent=2)
            if args.report is None:
                print(output)
            else:
                with args.report.open("x", encoding="utf-8") as destination:
                    destination.write(output + "\n")
            return 0 if result["ok"] else 1

        manager = DataManager(args.csv_file)
        report: dict[str, object] = {
            "source": str(args.csv_file),
            "analysis": manager.analyze_issues(),
        }

        if args.cleaned_output is not None:
            try:
                numeric_fill_value: object = float(args.numeric_fill)
            except ValueError:
                numeric_fill_value = args.numeric_fill
            cleaned = manager.clean_data(
                numeric_fill_value=numeric_fill_value,
                text_fill_value=args.text_fill,
            )
            cleaned.to_csv(args.cleaned_output, index=False)
            report["cleaning"] = {
                "output": str(args.cleaned_output),
                "rows_after": int(len(cleaned)),
                "rows_removed": int(manager.original_shape[0] - len(cleaned)),
                "numeric_fill": numeric_fill_value,
                "text_fill": args.text_fill,
            }

        serialized_report = json.dumps(report, indent=2, ensure_ascii=False)
        if args.report is None:
            print(serialized_report)
        else:
            args.report.write_text(serialized_report + "\n", encoding="utf-8")
    except (
        OSError,
        UnicodeDecodeError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as exc:
        parser.error(str(exc))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
