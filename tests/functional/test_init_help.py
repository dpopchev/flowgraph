"""The help of `fgraph init` names the line it adds to the ignore file of the repository.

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
    return " ".join(stored(["init", "--help"]).out.split())


def test_the_help_of_init_names_the_line_it_adds_to_the_ignore_file(helped: str) -> None:
    assert "In a git work tree it adds the line of local/ to the .gitignore" in helped


def test_the_help_of_init_names_the_ignore_file_at_the_root_of_the_repository(helped: str) -> None:
    assert ".gitignore at the root of the repository" in helped


def test_the_help_of_init_says_it_makes_the_ignore_file_when_there_is_none(helped: str) -> None:
    assert "and makes that file when there is none" in helped
