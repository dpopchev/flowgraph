"""The criterion of B-0046: a check with a bare -> is refused at the add and the amend of a Task.

A check in the form of board 1, a command then -> and an expected result, is refused with its line,
since the shell reads the arrow as a redirection; an arrow inside quotes is taken; a check a record
already holds is left as it is. Run end to end on a record in a temporary directory, through the
file adapters.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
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
XFAIL = pytest.mark.xfail(strict=True, reason="B-0046: a check with a bare -> is taken silently")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`; argparse's exit is the status."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: NOW,
            open_git=lambda _: None,
            load_config=read_config,
            run_check=lambda command, directory: 0,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


def development_on(cwd: Path) -> None:
    """Write `[development] enabled = true` as the config.toml of the record of cwd."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    (cwd / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1:]


@XFAIL
def test_an_add_with_a_bare_arrow_is_refused(tmp_path: Path) -> None:
    development_on(tmp_path)
    outcome = runs(tmp_path, ADD_STORY, [*ADD_FIRST, "--check", ARROW])
    assert refusal(outcome) == (2, [LINE])


@XFAIL
def test_a_refused_add_writes_no_task(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, ADD_STORY)
    before = runs(tmp_path, SHOW).out
    after = runs(tmp_path, [*ADD_FIRST, "--check", ARROW], SHOW).out
    assert after == before


@XFAIL
def test_an_amend_with_a_bare_arrow_is_refused(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS)
    outcome = runs(tmp_path, ["amend", "T-0001", "--check", ARROW])
    assert refusal(outcome) == (2, [LINE])


@XFAIL
def test_a_refused_amend_changes_no_check(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS)
    before = runs(tmp_path, SHOW).out
    after = runs(tmp_path, ["amend", "T-0001", "--check", ARROW], SHOW).out
    assert after == before


@pytest.mark.parametrize(
    "check",
    ["grep -q 'a -> b' README.md", 'grep -q "a -> b" README.md'],
    ids=["single-quoted", "double-quoted"],
)
def test_an_arrow_inside_quotes_is_taken_by_add(check: str, tmp_path: Path) -> None:
    development_on(tmp_path)
    outcome = runs(tmp_path, ADD_STORY, [*ADD_FIRST, "--check", check])
    assert outcome.status == 0


def test_a_check_in_a_record_with_a_bare_arrow_is_shown(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS)
    _rewrite_first_check(tmp_path)
    assert f"    check            {ARROW}\n" in runs(tmp_path, SHOW).out


def test_a_check_in_a_record_with_a_bare_arrow_keeps_the_status(tmp_path: Path) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS)
    _rewrite_first_check(tmp_path)
    assert runs(tmp_path, ["status"]).status == 0


def test_a_check_in_a_record_with_a_bare_arrow_is_left_by_an_amend_of_the_title(
    tmp_path: Path,
) -> None:
    development_on(tmp_path)
    runs(tmp_path, *WITH_CHECKS)
    _rewrite_first_check(tmp_path)
    assert runs(tmp_path, ["amend", "T-0001", "--title", "a new title"]).status == 0


def _rewrite_first_check(cwd: Path) -> None:
    """Put the arrow check in the file of S-0001 in place of the first check, as a record holds it."""
    path = cwd / ".fgraph" / "items" / "S-0001.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('check = "make test"', f'check = "{ARROW}"', 1), encoding="utf-8")
