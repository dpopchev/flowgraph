"""The criterion of the helps of commit and complete: they say what a guard Task changes.

Run through `fgraph` in a directory that holds no record: the help of a command needs none.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def never(*_: object) -> None:
    """The store or the git work tree of a record, which the help of a command never opens."""
    raise AssertionError("the help of a command opens no record")


def helped(command: str) -> str:
    """The help of the command, its whitespace normalized, run in a directory of no record."""
    outcome: Outcome = fgraph(
        [command, "--help"],
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=never,
        open_git=never,
    )
    assert outcome.status == 0
    return " ".join(outcome.out.split())


@pytest.mark.xfail(strict=True, reason="B-0181 T-1719 says what a guard Task changes")
def test_the_help_of_commit_says_it_refuses_a_task_that_changes_no_file() -> None:
    assert "fgraph refuses a Task that changes no file" in helped("commit")


@pytest.mark.xfail(strict=True, reason="B-0181 T-1719 says what a guard Task changes")
def test_the_help_of_complete_says_the_red_proof_takes_the_test_paths_files() -> None:
    text = helped("complete")
    assert (
        "the red proof takes the files under development.test_paths from the commit given" in text
    )


@pytest.mark.xfail(strict=True, reason="B-0181 T-1719 says what a guard Task changes")
def test_the_help_of_complete_says_a_guard_task_is_completed_at_a_commit_of_the_record() -> None:
    text = helped("complete")
    assert (
        "a guard Task that changes no file is completed at a commit that changes no file"
        " outside the record" in text
    )
