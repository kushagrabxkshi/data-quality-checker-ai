"""Read-only checks for single-answer evaluation CSVs. No cell data in reports."""
import csv
from pathlib import Path


def check(path: Path) -> dict:
    findings = []
    warnings = []
    ids = {}
    count = 0

    def flag(code, line, **details):
        findings.append(dict(code=code, line=line, **details))

    with path.open(encoding="utf-8-sig", newline="") as stream:
        if stream.buffer.peek(3).startswith(b"\xef\xbb\xbf"):
            warnings.append("utf8_bom_use_csv_dataset_or_utf8_sig")
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader, [])
            for field in ("input", "target"):
                if field not in header:
                    flag("missing_column", 1, field=field)
            if len(set(header)) != len(header):
                flag("duplicate_header", 1)
            if any(not name.strip() for name in header):
                flag("blank_header", 1)
            if not findings:
                for row in reader:
                    if not row:
                        continue
                    count += 1
                    line = reader.line_num
                    if len(row) != len(header):
                        flag("row_width", line)
                        continue
                    record = dict(zip(header, row))
                    for field in ("input", "target", "id"):
                        if field in record and not record[field].strip():
                            flag("blank_value", line, field=field)
                    key = record.get("id", "")
                    if key.strip():
                        if key in ids:
                            flag("duplicate_id", line, first_line=ids[key])
                        else:
                            ids[key] = line
        except csv.Error:
            flag("csv_parse_error", reader.line_num)
    if not count and not findings:
        flag("no_samples", 1)
    return dict(ok=not findings, records_scanned=count, findings=findings, warnings=warnings)
