"""`examples/formal-verification`: the checker and the Lean proofs say what the READMEs say they do."""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("relate")

FOLDER = Path(__file__).resolve().parents[1] / "examples" / "formal-verification"
CHECKER, LEAN = FOLDER / "python-checker", FOLDER / "lean"
SAME_REPLY = "send uses the last reply that judge saw"
SURE_ENOUGH = "send runs only if check.ok is true above 0.8"


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("formal_verification_check", CHECKER / "check.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module             # a dataclass looks its own module up
    spec.loader.exec_module(module)
    return module


def test_the_checker_breaks_the_first_two_versions_and_not_the_third(check):
    found = {folder.name: check.Checker(folder).check() for folder in check.VERSIONS}
    assert {name: c.tried for name, c in found.items()} == {"before": 85, "first-fix": 85, "after": 85}
    assert {name: [(text, runs) for text, runs, _ in c.broken] for name, c in found.items()} == {
        "before": [(SAME_REPLY, 64), (SURE_ENOUGH, 64)],
        "first-fix": [(SAME_REPLY, 48), (SURE_ENOUGH, 48)],
        "after": [],
    }
    assert not any(c.untried for c in found.values()), "every run was tried"


def test_the_checker_tries_each_side_of_every_bar_and_the_bar_itself(check):
    assert check.Checker(CHECKER / "after").kinds == [0.25, 0.5, 0.65, 0.8, 0.9]


def test_a_promise_about_a_step_that_is_not_there_is_refused(check, tmp_path):
    folder = shutil.copytree(CHECKER / "after", tmp_path / "after")
    (folder / "verify" / "promises.json").write_text('{"promises": [{"before": {"first": "jugde", "then": "send"}}]}')
    with pytest.raises(check.CannotCheck, match="jugde"):
        check.Checker(folder)


def _shown(capsys) -> str:
    return capsys.readouterr().out.strip()


def test_the_checkers_readme_shows_what_it_prints(check, capsys):
    assert check.main([]) == 1
    assert _shown(capsys) in (CHECKER / "README.md").read_text(encoding="utf-8")


def test_the_checker_cannot_finish_twenty_tries_and_the_lean_readme_shows_it(check, capsys):
    assert check.main([str(LEAN / "twenty-tries")]) == 3
    assert _shown(capsys) in (LEAN / "README.md").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("lake") is None, reason="Lean is not installed")
def test_lean_accepts_the_proofs_and_refuses_the_one_that_is_wrong(tmp_path):
    project = shutil.copytree(LEAN, tmp_path / "lean", ignore=shutil.ignore_patterns(".lake"))
    proved = subprocess.run(["lake", "build"], cwd=project, capture_output=True, text=True)
    assert proved.returncode == 0, proved.stdout + proved.stderr
    assert "sorry" not in proved.stdout, "a proof with a hole in it"
    refused = subprocess.run(["lake", "env", "lean", "NotProved.lean"], cwd=project, capture_output=True, text=True)
    assert refused.returncode == 1
    assert refused.stdout.strip() in (LEAN / "README.md").read_text(encoding="utf-8")
