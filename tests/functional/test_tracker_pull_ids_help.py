"""The help of the ids of `fgraph tracker pull` says every item when none is given (S-0384).

Run through `fgraph` in a directory that holds no record: the help of a command needs none.
"""

from pathlib import Path
from typing import Never

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


def never(*_: object) -> Never:
    """The store or the git work tree of a record, which the help of a command never opens."""
    raise AssertionError("the help of a command opens no record")


@pytest.fixture
def helped() -> str:
    outcome = fgraph(
        ["tracker", "pull", "--help"],
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=never,
        open_git=never,
    )
    return " ".join(outcome.out.split())


def test_the_help_of_pull_says_every_item_when_none_is_given(helped: str) -> None:
    assert "every item when none is given" in helped


def test_the_help_of_pull_no_longer_says_every_item_for_none(helped: str) -> None:
    assert "every item for none" not in helped
