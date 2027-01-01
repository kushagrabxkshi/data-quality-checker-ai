"""Compare two local Inspect runs without sending data to a model."""
import argparse
from collections import Counter
from hashlib import sha256
import json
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


def summarize(a, b):
    raw = rates([v[2] for v in a.values()], [v[2] for v in b.values()])
    dropped = Counter()
    left, right = [], []
    for k in a.keys() | b.keys():
        if k not in a or k not in b:
            dropped["unpaired"] += 1
        elif a[k][1] or b[k][1]:
            dropped["blank_reference"] += 1
        elif a[k][0] != b[k][0]:
            dropped["input_choices_or_target_changed"] += 1
        else:
            left.append(a[k][2])
            right.append(b[k][2])
    paired = rates(left, right)
    return {"recorded": raw, "shared_nonblank": paired,
            "excluded": dict(sorted(dropped.items())),
            "leader_changed": None if not paired else raw["leader"] != paired["leader"]}


def compare(first, second, scorer):
    return summarize(records(first, scorer), records(second, scorer))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--scorer", default="match")
    args = parser.parse_args()
    try:
        result = compare(args.first, args.second, args.scorer)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["excluded"]))


if __name__ == "__main__":
    raise SystemExit(main())
