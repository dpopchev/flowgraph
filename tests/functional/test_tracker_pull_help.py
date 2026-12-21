"""The help of `fgraph tracker pull` describes what a pull lists and how an asked drift is answered.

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
def helped() -> str:
    return " ".join(stored(["tracker", "pull", "--help"]).out.split())


def test_the_help_of_pull_says_the_lines_of_a_pull_come_in_this_order(helped: str) -> None:
    assert "The lines of a pull come in this order:" in helped


def test_the_help_of_pull_names_the_block_of_an_asked_drift(helped: str) -> None:
    assert (
        "each drift asked as a block of its record and tracker values, with the commands --keep "
        "and --take under each item" in helped
    )


def test_the_help_of_pull_names_the_outside_items_in_progress(helped: str) -> None:
    assert (
        "each outside item in progress, its external name, its type, its state and its title"
        in helped
    )


def test_the_help_of_pull_names_the_two_words_that_answer_a_drift(helped: str) -> None:
    assert "An asked drift is answered by --keep or --take, or by --resolution." in helped
