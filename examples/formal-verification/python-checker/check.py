"""A small prototype of the checker that docs/formal-verification.md proposes as `aip verify`.

    uv run python examples/formal-verification/python-checker/check.py [folder ...]

It runs a procedure on the real AIP engine once for every kind of answer the procedure can tell
apart, and checks the promises in the folder's `verify/promises.json` on every run. When a promise
is broken it prints the run that broke it.

Every answer is made up here. No model is called, no agent is asked and no script is started.

Exit codes: 0 every promise was kept in every run, 1 a promise is broken, 2 a folder could not be
checked, 3 no promise was broken but some runs were not tried."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator

from aip.compiler import compile_folder
from aip.model import Engine, Procedure, ScriptedResolver, answers, steps

HERE = Path(__file__).parent
VERSIONS = [HERE / "before", HERE / "first-fix", HERE / "after"]
MAX_RUNS, MAX_ITEMS = 2000, 3

Choose = Callable[[list], Any]


class CannotCheck(Exception):
    """The procedure uses something this prototype cannot make up an answer for."""


# ---------------------------------------------------------------- every run

def every_run(play: Callable[[Choose], Any]) -> Iterator[Any]:
    """Play a run once for every way its choices can go. `play` calls `choose(options)` wherever
    the run could go more than one way; the last choice moves on first, like the last digit of a
    counter."""
    planned: list[int] = []
    while True:
        taken: list[tuple[int, int]] = []

        def choose(options: list) -> Any:
            pick = planned[len(taken)] if len(taken) < len(planned) else 0
            taken.append((pick, len(options)))
            return options[pick]

        yield play(choose)
        while taken and taken[-1][0] + 1 == taken[-1][1]:
            taken.pop()
        if not taken:
            return
        planned = [pick for pick, _ in taken[:-1]] + [taken[-1][0] + 1]


def probabilities(graph) -> list[float]:
    """One probability of "yes" for each kind of answer the procedure can tell apart. An answer
    turns from false to true at 0.5, and a bar cuts the numbers in two, so this is every cut and
    one number on each side of it. Every cut is used for every question: a few runs too many,
    never one too few."""
    cuts = {0.5}
    for node in graph.nodes:
        get = node.properties.get
        for bar, operator, word in ((get("probability_above"), get("operator"), get("value")),
                                    (get("until_probability_above"), get("until_operator"), get("until_value"))):
            if bar is not None:  # a bar on "no" is a bar on 1 - p
                cuts.add(1 - bar if (operator == "!=") != (word == "false") else bar)
        if (below := get("check_below")) is not None:  # confidence is |2p - 1|
            cuts |= {(1 + below) / 2, (1 - below) / 2}
    ordered = sorted(cuts)
    between = [(low + high) / 2 for low, high in zip([0.0, *ordered], [*ordered, 1.0])]
    return sorted({round(p, 6) for p in [*ordered, *between]})


# ---------------------------------------------------------------- one run

class StandInEngine(Engine):
    """The real engine, except that a script is never started: `made_up` gives its output."""

    made_up: Callable[[dict, dict], dict]

    def _step(self, run, cursor, step) -> None:
        if step.kind != "Execute":
            return super()._step(run, cursor, step)
        state = cursor.view()
        steps.check_reads(run.procedure, step, state)
        given = self.made_up(steps.expects(run.procedure, step), steps.labels_of(step))
        outputs = steps.check_outputs(run.procedure, step, given, source="script")
        cursor.state.update(outputs)
        self._record(run, cursor, step, steps.project(step, state), outputs)
        self._after_step(run, cursor, step, set(outputs))


@dataclass
class Checker:
    folder: Path
    max_runs: int = MAX_RUNS
    max_items: int = MAX_ITEMS
    tried: int = 0
    untried: list[str] = field(default_factory=list)
    broken: list[tuple[str, int, list[dict]]] = field(default_factory=list)  # the promise, how many runs, the shortest

    def __post_init__(self) -> None:
        bundle, problems = compile_folder(self.folder)
        if bundle is None:
            raise CannotCheck("; ".join(str(p) for p in problems))
        self.procedure = Procedure.load(bundle)
        self.kinds = probabilities(bundle.graph)
        self.promises = [_promise(self.procedure, p) for p in
                         json.loads((self.folder / "verify" / "promises.json").read_text(encoding="utf-8"))["promises"]]

    def check(self) -> "Checker":
        found: dict[str, list[list[dict]]] = {text: [] for text, _ in self.promises}
        with tempfile.TemporaryDirectory() as tmp:
            for history in every_run(lambda choose: self.play(choose, Path(tmp))):
                self.tried += 1
                for text, kept in self.promises:
                    if not kept(history):
                        found[text].append(history)
                if self.tried == self.max_runs:
                    self.untried.append(f"stopped after {self.max_runs:,} runs")
                    break
        self.broken = [(text, len(runs), min(runs, key=len)) for text, runs in found.items() if runs]
        return self

    def play(self, choose: Choose, tmp: Path) -> list[dict]:
        """One run, start to finish. Returns its history: every step, what it read and what it gave."""
        written: dict[str, int] = {}

        def made_up(expected: dict, labels: dict) -> dict:
            return {key: value(key, kind, labels.get(key)) for key, kind in expected.items()}

        def value(key: str, kind: str, labels: list | None) -> Any:
            if kind == "string":  # a new text every time, so two texts are equal only when they are the same one
                written[key] = written.get(key, 0) + 1
                return f"{key} {written[key]}"
            if kind == "true_or_false":
                return choose([False, True])
            if kind in ("choice", "score") and labels:
                return choose(labels)
            if kind == "list":
                limit = f"lists of at most {self.max_items} items"
                if limit not in self.untried:
                    self.untried.append(limit)
                return [f"{key} item {i + 1}" for i in range(choose(list(range(self.max_items + 1))))]
            raise CannotCheck(f"this prototype cannot make up a {kind} for {key}")

        def judge(request) -> dict:
            for q in request.questions:
                if q.type != "true_or_false":
                    raise CannotCheck(f"this prototype cannot answer a {q.type} question ({q.name})")
            return {q.name: answers.true_or_false(choose(self.kinds)) for q in request.questions}

        engine = StandInEngine(ScriptedResolver(judge), home=tmp, workdir=tmp, batch=1)
        engine.made_up = made_up
        start = self.procedure.step(self.procedure.start)
        run = engine.start(self.procedure, made_up(steps.answer_with(start), steps.labels_of(start)))
        while run.pause is not None:
            run = engine.resume(run, {t["index"]: made_up(t["answer_with"], t.get("labels") or {}) for t in run.pause["tasks"]})
        if run.error is not None and run.error["error"] != "loop_cap":
            raise CannotCheck(f"a run failed: {run.error['message']}")
        return run.history


# ---------------------------------------------------------------- the promises

def _promise(procedure: Procedure, written: dict) -> tuple[str, Callable[[list[dict]], bool]]:
    """A promise from promises.json, as a sentence and a test on a run's history. Each one is about
    every time a step runs, and looks only at what happened earlier in that run."""
    (kind, p), = written.items()
    names = [s["name"] for s in procedure.describe()["steps"]]
    for role in ("first", "then", "step", "judge"):  # a misspelled step never runs, so its promise would always hold
        if role in p and p[role] not in names:
            raise CannotCheck(f"promises.json names the step {p[role]}, and there is none")

    if kind == "before":
        first, then = p["first"], p["then"]
        return (f"{then} runs only after {first} has run",
                lambda history: all(_last(history[:i], first) for i in _times(history, then)))

    if kind == "last_judged":
        step, key, judge = p["step"], p["key"], p["judge"]
        for name in (step, judge):
            if key not in {r.key for r in procedure.step_named(name).reads}:
                raise CannotCheck(f"{name} does not read {key}")

        def same(history: list[dict]) -> bool:
            for i in _times(history, step):
                judged = _last(history[:i], judge)
                if judged is None or judged["input"][key] != history[i]["input"][key]:
                    return False
            return True
        return f"{step} uses the last {key} that {judge} saw", same

    if kind == "only_if":
        step, bar = p["step"], p.get("probability_above")
        key, _, name = p["answer"].partition(".")
        source = next(s for s in names if procedure.step_named(s).produced_key() == key)

        def held(history: list[dict]) -> bool:
            for i in _times(history, step):
                given = _last(history[:i], source)
                if given is None or given["result"][name]["value"] is not p["is"]:
                    return False
                if bar is not None:
                    probability = answers.probability_of(given["result"][name], "true_or_false", p["is"])
                    if probability is None or probability <= bar:
                        return False
            return True
        above = "" if bar is None else f" above {bar}"
        return f"{step} runs only if {p['answer']} is {json.dumps(p['is'])}{above}", held

    raise CannotCheck(f"{kind} is not a promise this prototype knows")


def _times(history: list[dict], step: str) -> list[int]:
    return [i for i, entry in enumerate(history) if entry["step"] == step]


def _last(history: list[dict], step: str) -> dict | None:
    return next((entry for entry in reversed(history) if entry["step"] == step), None)


# ---------------------------------------------------------------- the report

def show(history: list[dict]) -> Iterator[str]:
    """A run in plain words: the steps that a model, an agent or a script did."""
    for entry in history:
        if entry["kind"] in ("Decide", "Task_Agent", "Execute"):
            read = ", ".join(v if isinstance(v, str) else f"{len(v)} {k}" for k, v in entry["input"].items() if isinstance(v, (str, list)))
            gave = ", ".join(f"{k} {json.dumps(v['value'])} at {v['noul']}" if isinstance(v, dict) and "noul" in v else str(v)
                             for k, v in entry["result"].items())
            yield f"{entry['step']:<11} read {read:<20}  gave {gave}"


def report(checker: Checker) -> int:
    kinds = ", ".join(str(p) for p in checker.kinds)
    print(f"{checker.folder.name}: {checker.tried:,} runs, with the model's answers at {kinds}")
    broken = {text: runs for text, runs, _ in checker.broken}
    for text, _ in checker.promises:
        if text in broken:
            print(f"  BROKEN  {text}  ({broken[text]:,} run{'s' if broken[text] > 1 else ''})")
        else:
            print(f"  {'OPEN  ' if checker.untried else 'kept  '}  {text}")
    for why in checker.untried:
        print(f"  not every run was tried: {why}")
    if checker.broken:
        print("  the shortest run that breaks the first one:")
        for line in show(checker.broken[0][2]):
            print(f"    {line}")
        return 1
    return 3 if checker.untried else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a procedure's promises on every kind of run.")
    parser.add_argument("folder", nargs="*", type=Path, default=VERSIONS)
    parser.add_argument("--max-runs", type=int, default=MAX_RUNS)
    parser.add_argument("--max-items", type=int, default=MAX_ITEMS)
    args = parser.parse_args(argv)
    codes = []
    for n, folder in enumerate(args.folder):
        if n:
            print()
        try:
            codes.append(report(Checker(folder.resolve(), args.max_runs, args.max_items).check()))
        except (CannotCheck, OSError) as why:
            print(f"{folder}: cannot check it: {why}", file=sys.stderr)
            codes.append(2)
    return next((code for code in (2, 1, 3) if code in codes), 0)


if __name__ == "__main__":
    sys.exit(main())
