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

## Comparing AI evaluations

[Check whether a different answer key changed the winner](tools/score_audit/README.md) using two saved Inspect AI logs. The optional standalone tool includes a local five-question demo and makes no model calls.
