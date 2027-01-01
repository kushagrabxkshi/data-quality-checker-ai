"""Optional local integration check. Uses only synthetic data and a mock model."""
import asyncio
import tempfile
from pathlib import Path
from importlib.metadata import version
from inspect_ai.dataset import csv_dataset, file_dataset
from inspect_ai.scorer import Target, match, exact
from inspect_ai.solver import TaskState
from inspect_ai.model import ModelOutput, ModelName
from eval_check import check


async def main():
    print("inspect-ai", version("inspect-ai"))
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "quiz.csv"
        path.write_text("input,target\nQuestion,\n", encoding="utf-8")
        sample = csv_dataset(str(path))[0]
        print("Blank answer loaded as", repr(sample.target), check(path))
        state = TaskState(model=ModelName("mockllm/model"), sample_id=1, epoch=1,
                          input=sample.input, messages=[],
                          output=ModelOutput.from_content("mockllm/model", "wrong"))
        for factory in [match, exact]:
            score = await factory()(state, Target(sample.target))
            print(factory.__name__, "on wrong answer:", score.value)
        path.write_text("input,target\nA,NA\nB,007\n", encoding="utf-8-sig")
        print("BOM preflight", check(path))
        for loader in [csv_dataset, file_dataset]:
            try:
                print(loader.__name__, [s.target for s in loader(str(path))])
            except ValueError as error:
                print(loader.__name__, type(error).__name__, str(error).replace(str(path), "quiz.csv"))
        path.write_text('input,target\nA,"yes\nB,no\n', encoding="utf-8")
        print("Unclosed quote preflight", check(path))
        try:
            print("Inspect rows loaded", len(csv_dataset(str(path))))
        except ValueError as error:
            print(type(error).__name__, str(error))

if __name__ == "__main__":
    asyncio.run(main())
