"""`examples/formal-verification`: the three versions of its reply loop do what its README says."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("relate")

FOLDER = Path(__file__).resolve().parents[1] / "examples" / "formal-verification"


@pytest.fixture(scope="module")
def example():
    spec = importlib.util.spec_from_file_location("formal_verification_example", FOLDER / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_loop_can_send_a_reply_nothing_judged_until_the_gate_uses_its_bar(example):
    assert len(example.situations()) == 40
    broken = {version: example.broken(version) for version in example.VERSIONS}
    assert {version: len(found) for version, found in broken.items()} == {"before": 27, "first-fix": 18, "after": 0}
    assert all(len(s) == example.TRIES and s[-1] <= example.BAR for s in broken["before"]), "only a run that used every try"
    assert {s[-1] for s in broken["first-fix"]} == {0.80, 0.70}, "true for the route, but not above the loop's bar"


def test_the_readme_shows_what_the_script_prints(example, capsys):
    example.main()
    assert capsys.readouterr().out.strip() in (FOLDER / "README.md").read_text(encoding="utf-8")
