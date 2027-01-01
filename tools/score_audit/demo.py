"""Reproduce an answer-key drift incident with two real Inspect logs, no inference."""
import tempfile
from pathlib import Path
from inspect_ai import Task, eval
from inspect_ai.dataset import Sample
from inspect_ai.model import ModelOutput
from inspect_ai.scorer import match
from inspect_ai.solver import solver
from score_audit import compare
import json


@solver
def fixed_answers(answers):
    async def solve(state, generate):
        state.output = ModelOutput.from_content("mockllm/model", answers[int(state.sample_id)-1])
        return state
    return solve


def run(folder):
    logs = []
    for name, key, answers in [
        ("A", ["2","4","6","",""], ["2","9","9","9","9"]),
        ("B", ["2","4","6","8","10"], ["2","4","9","9","9"]),
    ]:
        rows = [Sample(id=i, input=f"What is {i} + {i}?", target=t)
                for i,t in enumerate(key,1)]
        task = Task(name="addition_"+name, dataset=rows, solver=fixed_answers(answers), scorer=match())
        log = eval(task, model="mockllm/model", log_dir=str(folder),
                   log_format="eval", display="none")[0]
        if log.status != "success":
            raise RuntimeError(log.error)
        logs.append(Path(log.location))
    return compare(*logs, "match")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(run(folder), indent=2))
