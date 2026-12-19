"""Run both versions of the refund procedure on the real AIP engine.

    uv run python examples/formal-verification/run.py

The decision model's answers are made up here, so no model or API key is needed. The refund
script is a stand-in and sends nothing.

The promise being checked: send_refund runs only after check_rule has run, and only when every
rule was met."""

from __future__ import annotations

import itertools
import json
import shutil
import tempfile
from pathlib import Path

from aip.compiler import compile_folder
from aip.model import Engine, Procedure, ScriptedResolver, answers

HERE = Path(__file__).parent
YES, NO = 0.95, 0.10  # the probability the made-up model gives to "the request meets this rule"


def load(folder: Path) -> Procedure:
    bundle, problems = compile_folder(folder)
    assert bundle is not None, [str(p) for p in problems]
    return Procedure.load(bundle)


def run(procedure: Procedure, product: str, probabilities: list[float]) -> tuple[str, int, bool]:
    """Returns what happened, how many rules were checked, and whether the promise was kept."""
    asked = iter(probabilities)

    def model(request):
        return {q.name: answers.true_or_false(next(asked)) for q in request.questions}

    with tempfile.TemporaryDirectory() as tmp:
        engine = Engine(ScriptedResolver({"check_rule": model}), home=Path(tmp), workdir=Path(tmp))
        result = engine.start(procedure, {"request": "I want a refund.", "product": product})
    assert result.status in ("done", "paused"), result.error
    steps = [entry["step"] for entry in result.history]
    checked = steps.count("check_rule")
    assert checked == len(probabilities), (checked, probabilities)
    sent = "send_refund" in steps
    kept = not sent or (checked > 0 and all(p > 0.8 for p in probabilities))
    return ("refund sent" if sent else "asked a person"), checked, kept


def show(version: str) -> None:
    procedure = load(HERE / version)
    print(f"\n{version}: compiles with no errors")
    for title, product, probabilities in [
        ("laptop, both rules met", "laptop", [YES, YES]),
        ("laptop, one rule not met", "laptop", [YES, NO]),
        ("shoes, rule met", "shoes", [YES]),
        ("headphones, not in the rules file", "headphones", []),
    ]:
        outcome, checked, kept = run(procedure, product, probabilities)
        print(f"  {title:<35} rules checked: {checked}   {outcome:<15} {'ok' if kept else 'PROMISE BROKEN'}")


def sweep(version: str, most: int = 3) -> None:
    """Every mix of yes and no answers, for lists of 0 to `most` rules."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "refund"
        shutil.copytree(HERE / version, folder)
        rules = {str(n): [f"rule {i}" for i in range(n)] for n in range(most + 1)}
        (folder / "assets" / "rules.json").write_text(json.dumps(rules))
        procedure = load(folder)
    broken, total = [], 0
    for n in range(most + 1):
        for probabilities in itertools.product([YES, NO], repeat=n):
            total += 1
            if not run(procedure, str(n), list(probabilities))[2]:
                broken.append(n)
    where = f", with this many rules: {sorted(set(broken))}" if broken else ""
    print(f"  {version:<7} {total} situations, promise broken in {len(broken)}{where}")


if __name__ == "__main__":
    for version in ("before", "after"):
        show(version)
    print("\nEvery mix of yes and no answers, for 0 to 3 rules:")
    for version in ("before", "after"):
        sweep(version)
