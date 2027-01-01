# Did the answer key change the winner?

Compare two saved Inspect AI evaluation logs locally. The script checks whether the recorded leader changes when you keep only paired rows with the same input, choices and nonblank references. It makes no model calls. It is a standalone analysis tool, independent of Inspect AI.

## Try the five-question demo

From this directory, in an isolated Python 3.12 environment, run

```sh
python -m pip install inspect-ai==0.3.299
python demo.py
python -m unittest -v
```

The demo creates two real .eval files with fixed responses using Inspect's mock model. It deletes the temporary files when finished. The answer keys differ in the last two rows.

| Addition | A reference | A answer | B reference | B answer |
|---|---|---|---|---|
| 1 + 1 | 2 | 2 | 2 | 2 |
| 2 + 2 | 4 | 9 | 4 | 4 |
| 3 + 3 | 6 | 9 | 6 | 9 |
| 4 + 4 | blank | 9 | 8 | 9 |
| 5 + 5 | blank | 9 | 10 | 9 |

On Inspect AI 0.3.299, match() gives A credit for both blank references. A leads 3/5 to 2/5. Restricting the comparison to the three consistent rows puts B ahead 2/3 to 1/3. This controlled example illustrates [Inspect issue 5525](https://github.com/UKGovernmentBEIS/inspect_ai/issues/5525). Other versions may score differently. The demo pins this version for reproducibility.

## Check your own logs

```sh
python score_audit.py first.eval second.eval --scorer match
```

Use trusted local files from the same task and scorer settings. The report lists correct and total counts as [correct, total]. Exit 0 means no exclusions, 1 means review the excluded rows, and 2 indicates an argument or handled input error. Inspect can raise other errors for unreadable logs. Do not upload private logs. By default, successful JSON output contains only aggregate counts and comparisons. Add `--show-ids` to include each ID, epoch and outcome in local JSON. IDs can contain sensitive data. Keep that output private.

Rows pair by sample ID and epoch. Each excluded pair receives one reason, in order of priority — unmatched ID or epoch, blank reference on either side, or changed input, choices or reference. A list containing even one blank reference is conservatively excluded. The tool rejects duplicate keys, errors, missing scores and scores other than C or I. With no remaining pairs, the shared leader and change indicator are null. Moving into or out of a tie counts as a change.

This is a sensitivity check, not a corrected leaderboard. Verify that the task, prompt, scorer, data and matching IDs are comparable. It cannot detect every difference, including changed external files, hidden metadata or differences in model settings. It counts each sample-epoch equally, without Inspect's reducers, weights or uncertainty estimates. It does not determine statistical significance, repair answers or rescore outputs. Blank targets may be intentional for some tasks. Review the excluded rows before drawing conclusions.

If you find a discrepancy, share only a synthetic example, Inspect version, scorer name, and expected counts. Never submit real model logs or credentials.

## A tie can hide ten disagreements

Two public AIME 2026 runs scored 15/30 each. They got ten questions right together and ten wrong together. Five went only to A, and five only to B. The `paired_counts` field shows this split. A tie in overall accuracy can conceal different failure cases.

Reproduce this example with [jeqcho's published validation logs](https://huggingface.co/datasets/jeqcho/llm-ensembles-13-inspect-evals-validation/tree/826a22554141b4a3a33c3c84ec1a882020cf6cec) at a pinned revision. Review the source before downloading. Use a fresh directory with the script and Inspect AI 0.3.299 installed.

```sh
curl -fL 'https://huggingface.co/datasets/jeqcho/llm-ensembles-13-inspect-evals-validation/resolve/826a22554141b4a3a33c3c84ec1a882020cf6cec/aime2026/2026-04-25T01-54-11-00-00_aime2026_Y3n6Ys7aq87TE8fmBVv6Mi.eval' -o A.eval
curl -fL 'https://huggingface.co/datasets/jeqcho/llm-ensembles-13-inspect-evals-validation/resolve/826a22554141b4a3a33c3c84ec1a882020cf6cec/aime2026/2026-04-25T02-01-51-00-00_aime2026_3WJZwVbXMqYjJigAMkthDd.eval' -o B.eval
curl -fL 'https://huggingface.co/datasets/jeqcho/llm-ensembles-13-inspect-evals-validation/resolve/826a22554141b4a3a33c3c84ec1a882020cf6cec/aime2025/2026-04-25T00-54-42-00-00_aime2025_j6mM2vGjzBmLTAN7xqNGGs.eval' -o C.eval
python score_audit.py A.eval B.eval --scorer aime_scorer
python score_audit.py A.eval C.eval --scorer aime_scorer
```

C comes from AIME 2025. This deliberate cross-year comparison returns exit 1. Although 29 ID and epoch pairs coincide, all 29 differ in content. Two records are unpaired. The shared comparison is null. This is a negative control, not an error in the published dataset. The comparison cannot tell whether identical rows were evaluated under comparable conditions.

The example and paired analysis were developed and tested with OpenAI Codex. The dataset publisher has no implied affiliation with this tool.
