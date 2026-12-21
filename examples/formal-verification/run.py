"""Run three versions of the reply procedure on the real AIP engine.

    uv run python examples/formal-verification/run.py

The decision model's answers and the agent's replies are made up here, so no model or API key is
needed. The send script is a stand-in and sends nothing.

The promise being checked: a reply is sent only if it is the last one judge saw, and judge was more
than 0.8 sure that it is good."""

from __future__ import annotations

import itertools
import tempfile
from pathlib import Path

from aip.compiler import compile_folder
from aip.model import Engine, Procedure, ScriptedResolver, answers

HERE = Path(__file__).parent
VERSIONS = ("before", "first-fix", "after")
BAR, TRIES = 0.8, 3  # the loop's own numbers: With Probability_Above 0.8, At_Most 3
CASES = [
    ("the first reply is good", (0.95,)),
    ("the second reply is good", (0.10, 0.95)),
    ("no reply is good", (0.10, 0.10, 0.10)),
    ("the model is never sure enough", (0.70, 0.70, 0.70)),
]


def load(version: str) -> Procedure:
    bundle, problems = compile_folder(HERE / version)
    assert bundle is not None and not problems, [str(p) for p in problems]
    return Procedure.load(bundle)


def run(procedure: Procedure, probabilities: tuple[float, ...]) -> tuple[str, bool]:
    """One run in which judge gives these probabilities, in order. Returns what happened and
    whether the promise was kept."""
    scripted, judged, written = iter(probabilities), [], 0

    def judge(request):
        judged.append((request.state["reply"], next(scripted)))
        return {"ok": answers.true_or_false(judged[-1][1])}

    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(ScriptedResolver({"judge": judge}), home=Path(tmp), workdir=Path(tmp))
        result = engine.start(procedure, {"message": "Where is my order?"})
        while result.status == "paused" and result.pause["step"] in ("draft", "fix"):
            written += 1
            result = engine.resume(result, {"reply": f"reply {written}"})
    assert result.status in ("done", "paused"), result.error
    assert len(judged) == len(probabilities), (judged, probabilities)
    if result.status == "paused":
        assert result.pause["step"] == "ask_person", result.pause
        return "asked a person", True
    sent = result.result["reply"]
    return f"sent {sent}", judged[-1][0] == sent and judged[-1][1] > BAR


def situations(probabilities: tuple[float, ...] = (0.95, 0.80, 0.70, 0.10)) -> list[tuple[float, ...]]:
    """Every order in which judge can give these probabilities: a run stops being judged at the
    first one above the bar, or after the last try."""
    return [s for n in range(1, TRIES + 1) for s in itertools.product(probabilities, repeat=n)
            if all(p <= BAR for p in s[:-1]) and (s[-1] > BAR or n == TRIES)]


def broken(version: str) -> list[tuple[float, ...]]:
    procedure = load(version)
    return [s for s in situations() if not run(procedure, s)[1]]


def main() -> None:
    for version in VERSIONS:
        procedure = load(version)
        print(f"{version}: compiles with no errors")
        for title, probabilities in CASES:
            outcome, kept = run(procedure, probabilities)
            print(f"  {title:<32} {outcome:<16} {'ok' if kept else 'PROMISE BROKEN'}")
        print()
    print(f"Every order of the answers 0.95, 0.80, 0.70 and 0.10, {len(situations())} situations:")
    for version in VERSIONS:
        print(f"  {version:<10} promise broken in {len(broken(version))}")


if __name__ == "__main__":
    main()
