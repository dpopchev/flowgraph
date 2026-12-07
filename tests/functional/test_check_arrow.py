"""The criterion of B-0046: a check with a bare -> is refused at the add and the amend of a Task.

A check in the form of board 1, a command then -> and an expected result, is refused with its line,
since the shell reads the arrow as a redirection; an arrow inside quotes is taken; a check a record
already holds is left as it is. Run end to end on a record in a temporary directory, through the
file adapters.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "a title", *CRITERION]
ADD_FIRST = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
ADD_SECOND = ["add", "task", "another task", "--parent", "S-0001", "--output", "another output"]
WITH_CHECKS = [
    ADD_STORY,
    [*ADD_FIRST, "--check", "make test"],
    [*ADD_SECOND, "--check", "make test"],
]
SHOW = ["show", "S-0001"]
ON = "[development]\nenabled = true\n"
ARROW = "grep -c 'hello' work.txt -> 1"
LINE = (
    "fgraph: error: a check takes no -> with an expected result: it is one shell command"
    " judged by its exit status -- the shell reads a bare -> as a redirection into a file"
)

CONFIGURED: Effects = {"load_config": read_config, "run_check": lambda command, directory: 0}


def development_on(cwd: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of cwd."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    (cwd / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1:]


def test_an_add_with_a_bare_arrow_is_refused(tmp_path: Path) -> None:
    development_on(tmp_path)
    outcome = runs(tmp_path, ADD_STORY, [*ADD_FIRST, "--check", ARROW], **CONFIGURED)
    assert refusal(outcome) == (2, [LINE])


def test_a_refused_add_writes_no_task(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, ADD_STORY, **CONFIGURED)
    before = runs(tmp_path, SHOW, **CONFIGURED).out
    after = runs(tmp_path, [*ADD_FIRST, "--check", ARROW], SHOW, **CONFIGURED).out
    assert after == before


def test_an_amend_with_a_bare_arrow_is_refused(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS, **CONFIGURED)
    outcome = runs(tmp_path, ["amend", "T-0001", "--check", ARROW], **CONFIGURED)
    assert refusal(outcome) == (2, [LINE])


def test_a_refused_amend_changes_no_check(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS, **CONFIGURED)
    before = runs(tmp_path, SHOW, **CONFIGURED).out
    after = runs(tmp_path, ["amend", "T-0001", "--check", ARROW], SHOW, **CONFIGURED).out
    assert after == before


@pytest.mark.parametrize(
    "check",
    ["grep -q 'a -> b' README.md", 'grep -q "a -> b" README.md'],
    ids=["single-quoted", "double-quoted"],
)
def test_an_arrow_inside_quotes_is_taken_by_add(check: str, tmp_path: Path) -> None:
    development_on(tmp_path)
    outcome = runs(tmp_path, ADD_STORY, [*ADD_FIRST, "--check", check], **CONFIGURED)
    assert outcome.status == 0


def test_a_check_in_a_record_with_a_bare_arrow_is_shown(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS, **CONFIGURED)
    _rewrite_first_check(tmp_path)
    assert f"    check            {ARROW}\n" in runs(tmp_path, SHOW, **CONFIGURED).out


def test_a_check_in_a_record_with_a_bare_arrow_keeps_the_status(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS, **CONFIGURED)
    _rewrite_first_check(tmp_path)
    assert runs(tmp_path, ["status"], **CONFIGURED).status == 0


def test_a_check_in_a_record_with_a_bare_arrow_is_left_by_an_amend_of_the_title(
    tmp_path: Path,
) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS, **CONFIGURED)
    _rewrite_first_check(tmp_path)
    assert runs(tmp_path, ["amend", "T-0001", "--title", "a new title"], **CONFIGURED).status == 0


def _rewrite_first_check(cwd: Path) -> None:
    """Put the arrow check in S-0001 in place of its first check, as a record holds it."""
    path = cwd / ".fgraph" / "items" / "S-0001.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('check = "make test"', f'check = "{ARROW}"', 1), encoding="utf-8")
