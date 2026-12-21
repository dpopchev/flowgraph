"""The help of `fgraph config set` and of `fgraph release` say what a plain run does (S-0384).

Run through `fgraph` in a directory that holds no record: the help of a command needs none.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Never

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


def never(*_: object) -> Never:
    """The store or the git work tree of a record, which the help of a command never opens."""
    raise AssertionError("the help of a command opens no record")


def helped(argv: Sequence[str]) -> str:
    """The help of the command, on one line."""
    outcome = fgraph(
        argv,
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=never,
        open_git=never,
    )
    return " ".join(outcome.out.split())


def test_the_help_of_config_set_says_none_is_refused_for_a_key_of_free_text() -> None:
    assert "The value none is refused for a key of free text" in helped(["config", "set", "--help"])


def test_the_help_of_config_set_names_config_unset() -> None:
    assert "fgraph config unset KEY clears it" in helped(["config", "set", "--help"])


def test_the_help_of_release_says_a_run_with_no_flag_tags_nothing() -> None:
    assert "A run with no flag prints the plan and tags nothing" in helped(["release", "--help"])
