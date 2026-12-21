"""The refusal of a landing beside a dirty checkout of main, with fake work trees.

The fake work tree is on main and answers uncommitted_files with a list; open_git opens it at the
record and nothing else.
"""

from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.commit import OpenGit, WorkTree
from flowgraph.development.land_clean import check_checkout_clean
from flowgraph.development.way import LandError

pytestmark = pytest.mark.view

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"


def never(*_: object) -> Never:
    """A step that the check never reaches."""
    raise AssertionError("the check asks nothing here")


def opening(changed: list[str]) -> OpenGit:
    """An open_git opening a work tree on main with those files changed, for any path."""
    work_tree = WorkTree(
        path=HERE,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: "main",
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        uncommitted_files=lambda: changed,
        uncommitted_beside_merge=lambda: changed,
    )
    return lambda _: work_tree


def refused(changed: list[str]) -> str:
    """The message of the LandError the check raises beside those files changed."""
    with pytest.raises(LandError) as error:
        check_checkout_clean("S-0001", RECORD, opening(changed))
    return str(error.value)


def test_one_file_changed_is_refused_with_the_line_whole() -> None:
    assert refused(["other.txt"]) == (
        "S-0001 cannot land: the checkout of main holds changes not committed: other.txt"
        " -- nothing is merged; commit each or take it back"
    )


def test_two_files_are_joined_in_the_order_read() -> None:
    assert refused(["new.txt", "other.txt"]).split("committed: ")[1].split(" --")[0] == (
        "new.txt, other.txt"
    )


def test_a_clean_checkout_passes() -> None:
    assert check_checkout_clean("S-0001", RECORD, opening([])) is None
