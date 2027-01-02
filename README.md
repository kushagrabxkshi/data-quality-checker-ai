# Data Quality Checker

A local-first CSV analyzer and cleaner with a small Python API, a command-line
interface, and an optional Streamlit UI. The core quality report is deterministic
and does not require an AI model.

## Install

Python 3.10 or newer is required.

```bash
python -m pip install .
```

To run the optional web app:

```bash
python -m pip install ".[app]"
streamlit run app.py
```

To enable the optional local AI suggestion:

```bash
python -m pip install ".[app,ai]"
```

The Flan-T5 model is downloaded from Hugging Face when you first request a
suggestion and then runs locally. The prompt contains only column names and
missing-value counts, not cell values. CSV analysis and cleaning run locally;
the app does not upload the dataset.

## Command line

Inspect a file and print a JSON report:

```bash
data-quality-check sample.csv
```

Write the report and a cleaned copy to separate files:

```bash
data-quality-check sample.csv \
  --report quality-report.json \
  --cleaned-output sample-cleaned.csv \
  --numeric-fill 0 \
  --text-fill Unknown
```

The source CSV is never overwritten. By default, cleaning removes entirely empty
rows and duplicate rows, fills missing numeric cells with `0`, and fills missing
text cells with `Unknown`. Those values are only defaults; choose values that
make sense for your data. Leave off `--cleaned-output` to analyze without
changing or writing data.

The JSON report includes the source path, row and column counts, missing-value
counts, duplicate count, and inferred column types. When cleaning is requested,
it also records the output path and number of rows removed.

In the Streamlit app, the cleaned preview stays available while you review it
and download it, and you can download the analysis as JSON. If the tool does
not fit your workflow, please open a
[workflow feedback issue](https://github.com/kushagrabxkshi/data-quality-checker-ai/issues/new?template=workflow-feedback.yml).
Describe the task and expected result, but do not attach private or sensitive
datasets.

## Python API

```python
from data_logic import DataManager

manager = DataManager("sample.csv")
print(manager.analyze_issues())

cleaned = manager.clean_data(
    numeric_fill_value=None,  # Keep numeric missing values unchanged.
    text_fill_value="Not provided",
)
cleaned.to_csv("sample-cleaned.csv", index=False)
```

`clean_data` modifies the manager's in-memory DataFrame. Keep an untouched
original file or create another `DataManager` if you need both versions.

## Development

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
```

The core package depends on pandas only. The optional web app and local model
have additional dependencies.

## Current scope

The checker reports missing values, exact duplicate rows, dimensions, and
inferred data types. It does not infer whether a value is correct for your
business domain or decide which cleaning policy is appropriate.

## License

MIT. See [LICENSE](LICENSE).

## Check evaluation CSVs before scoring

Use `--eval-check` for a read-only check of UTF-8 comma-separated files with one plain-text input and target per row and an optional id column.

### Run locally

Use Python 3.10 or later in a virtual environment.

```sh
python -m pip install .
data-quality-check demo.csv --eval-check
python -m unittest discover -s tests -v
```

The demo intentionally returns 1. It has two missing answers and a repeated ID. Exit 0 means the file passed the structural checks. Exit 2 means invalid arguments or an I/O problem. Use --report with a new path for JSON output. The mode rejects --cleaned-output. It does not call an AI service. A report contains physical line numbers ending each record, field identifiers and codes, without cell values.

### Why this matters

On the demo file, the existing optional cleaner inferred numeric values, removed a repeated row and changed NA and 007. Those steps can be useful in a spreadsheet but can alter a benchmark. The new mode parses raw text before pandas gets involved and leaves corrections to the dataset owner. Fix missing targets from the answer key, check repeated IDs against the source and inspect malformed quotes. Avoid inserting guessed answers. A BOM warning means some loaders need explicit UTF-8-SIG decoding.

### Limits

This is a strict profile. Blank targets may be intentional for other scoring methods. Custom field mappings, JSON lists of answers, semantic correctness, normalization of IDs and other delimiters are outside scope. IDs are compared literally. The Python CSV parser has a field-size limit and cannot detect every malformed export. A header error stops row checks. Findings and unique IDs consume memory. A passing result does not certify compatibility with every loader.

### Optional reproduction

In a separate Python 3.12 environment install inspect-ai==0.3.299 and run python verify_inspect.py here. It uses local synthetic inputs, no inference or network requests. C means correct and I means incorrect. Inspect may change in later versions. This reproduces known issues [5525](https://github.com/UKGovernmentBEIS/inspect_ai/issues/5525) and [5474](https://github.com/UKGovernmentBEIS/inspect_ai/issues/5474). No Inspect code was modified.

## Comparing AI evaluations

[Check whether a different answer key changed the winner](tools/score_audit/README.md) using two saved Inspect AI logs. The optional standalone tool includes a local five-question demo and makes no model calls.

[Download the offline Score Audit viewer](https://github.com/kushagrabxkshi/data-quality-checker-ai/raw/refs/heads/main/tools/score_audit/viewer.html?download=1) and open the saved HTML file in a browser. If you see source code, save the file as `viewer.html`. No installation is required. Two runs scored 15/30 each, yet disagreed on ten questions. Try **Different years** to see why matching IDs alone can be misleading.

The viewer includes aggregate counts for all 153 pairs of 18 [public AIME runs](https://huggingface.co/datasets/jeqcho/llm-ensembles-13-inspect-evals-validation/tree/826a22554141b4a3a33c3c84ec1a882020cf6cec). To try your own data, save the CLI's JSON output and choose **Open JSON**. Use aggregate reports under 2 MB. The viewer displays shared scores and exclusions, ignores sample IDs and makes no network requests. It does not read raw .eval files. To report a problem, [open an issue](https://github.com/kushagrabxkshi/data-quality-checker-ai/issues/new) with synthetic counts and the expected outcome. Keep private files local.

OpenAI Codex developed and tested the viewer. Run `node tools/score_audit/test_viewer.cjs` to check the comparisons and JSON handling.
