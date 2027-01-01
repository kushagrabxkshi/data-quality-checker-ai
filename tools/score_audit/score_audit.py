"""Compare two local Inspect runs without sending data to a model."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from inspect_ai.log import read_eval_log_samples


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).digest()


def records(path, scorer):
    if not path.is_file() or path.suffix != ".eval":
        raise ValueError("Expected a local .eval file")
    seen = {}
    for sample in read_eval_log_samples(path.resolve()):
        key = sample.id, sample.epoch
        if key in seen:
            raise ValueError("Duplicate sample ID and epoch")
        score = (sample.scores or {}).get(scorer)
        value = score.value if score is not None else None
        if sample.error is not None or value not in ("C", "I"):
            raise ValueError("Every sample must have the selected binary C/I score and no error")
        data = sample.model_dump(mode="json", include={"input", "choices", "target"})
        targets = sample.target if isinstance(sample.target, list) else [sample.target]
        blank = not targets or any(not item.strip() for item in targets)
        seen[key] = digest(data), blank, int(value == "C")
    if not seen:
        raise ValueError("No scored samples")
    return seen


def rates(a, b):
    if not a or not b:
        return None
    diff = sum(a)*len(b) - sum(b)*len(a)
    return {"A": [sum(a), len(a)], "B": [sum(b), len(b)],
            "leader": "A" if diff > 0 else "B" if diff < 0 else "tie"}


def summarize(a, b, *, show_ids=False):
    raw = rates([v[2] for v in a.values()], [v[2] for v in b.values()])
    dropped = Counter()
    left, right = [], []
    counts = {"both_correct": 0, "only_a": 0, "only_b": 0, "both_wrong": 0}
    details = []
    # Keep log order even when integer and text IDs are mixed.
    for k in dict.fromkeys([*a, *b]):
        if k not in a or k not in b:
            outcome = "unpaired"
        elif a[k][1] or b[k][1]:
            outcome = "blank_reference"
        elif a[k][0] != b[k][0]:
            outcome = "input_choices_or_target_changed"
        else:
            left.append(a[k][2])
            right.append(b[k][2])
            if a[k][2] == b[k][2]:
                outcome = "both_correct" if a[k][2] else "both_wrong"
            else:
                outcome = "only_a" if a[k][2] else "only_b"
        if outcome in counts:
            counts[outcome] += 1
        else:
            dropped[outcome] += 1
        if show_ids:
            details.append({"id": k[0], "epoch": k[1], "outcome": outcome})
    paired = rates(left, right)
    result = {
        "paired_counts": counts,
        "recorded": raw,
        "shared_nonblank": paired,
        "excluded": dict(sorted(dropped.items())),
        "leader_changed": None if not paired else raw["leader"] != paired["leader"],
    }

    if show_ids:
        result["rows"] = details
    return result


def compare(first, second, scorer, *, show_ids=False):
    return summarize(records(first, scorer), records(second, scorer), show_ids=show_ids)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--scorer", default="match")
    parser.add_argument("--show-ids", action="store_true",
                        help="include potentially sensitive sample IDs and epochs in JSON")
    args = parser.parse_args()
    try:
        result = compare(args.first, args.second, args.scorer, show_ids=args.show_ids)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["excluded"]))


if __name__ == "__main__":
    raise SystemExit(main())
