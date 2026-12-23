"""The help of `fgraph release` names the Story an earlier release let through with no answer.

The help of `fgraph status` names the outside items in progress it lists.
Run through `run` in a directory that holds no record: the help of a command needs none.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Never

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def never(*_: object) -> Never:
    """The store or the git work tree of a record, which the help of a command never opens."""
    raise AssertionError("the help of a command opens no record")


def stored(argv: Sequence[str]) -> Outcome:
    """Run the command in a directory that holds no record."""
    return fgraph(
        argv,
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=never,
        open_git=never,
    )


@pytest.fixture
def released() -> str:
    return " ".join(stored(["release", "--help"]).out.split())


@pytest.fixture
def statused() -> str:
    return " ".join(stored(["status", "--help"]).out.split())


def test_the_help_of_release_names_the_story_an_earlier_release_let_through(released: str) -> None:
    assert (
        "A Story an earlier release let through with no answer of fgraph verify is named on a "
        "line of its own" in released
    )


def test_the_help_of_release_says_that_story_does_not_hold_the_release(released: str) -> None:
    assert "and does not hold the release" in released


def test_the_help_of_release_says_the_story_it_names_has_a_when_that_tags(released: str) -> None:
    assert "whose When opens with the command that tags, as fgraph release --yes" in released


def test_the_help_of_status_names_in_progress(statused: str) -> None:
    assert "After In Progress it lists" in statused


def test_the_help_of_status_names_the_outside_items(statused: str) -> None:
    assert "the outside items in progress" in statused


def test_the_help_of_status_names_the_last_tracker_pull(statused: str) -> None:
    assert "the last fgraph tracker pull saw" in statused
