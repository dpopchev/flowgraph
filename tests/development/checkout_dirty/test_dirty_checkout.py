"""The files changed and not committed in the checkout of main, with fake work trees.

Each fake work tree answers uncommitted_files with a list and names its branch and the worktree
of main; open_git opens the work tree at each path it is given, and none at any other.
"""

from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.checkout_dirty import dirty_checkout
from flowgraph.development.commit import OpenGit, WorkTree

pytestmark = pytest.mark.view

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"
MAIN_HERE = Path("/src/main")
BRANCH = "wi/S-0001-a"


def never(*_: object) -> Never:
    """A step that the read never reaches."""
    raise AssertionError("the read asks nothing here")


def tree(path: Path, branch: str, changed: list[str], main: Path | None) -> WorkTree:
    """A work tree at path, on branch, with those files changed, its main worktree at main."""
    return WorkTree(
        path=path,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: branch,
        find_branches=never,
        find_worktree=lambda _: main,
        find_worktrees=never,
        uncommitted_files=lambda: changed,
        uncommitted_beside_merge=lambda: changed,
    )


def opening(*trees: WorkTree) -> OpenGit:
    """An open_git that opens the work tree holding the path, and none for a path in no tree."""

    def open_at(path: Path) -> WorkTree | None:
        holding = [work_tree for work_tree in trees if path.is_relative_to(work_tree.path)]
        return max(holding, key=lambda work_tree: len(work_tree.path.parts), default=None)

    return open_at


def test_the_files_of_a_work_tree_on_main_are_listed() -> None:
    on_main = tree(HERE, "main", ["other.txt"], None)
    assert dirty_checkout(RECORD, opening(on_main)) == ["other.txt"]


def test_a_file_under_the_directory_of_the_record_is_left_out() -> None:
    on_main = tree(HERE, "main", [".fgraph/stories/S-0001.toml", "other.txt"], None)
    assert dirty_checkout(RECORD, opening(on_main)) == ["other.txt"]


def test_from_a_work_item_the_files_of_the_work_tree_of_main_are_listed_not_its_own() -> None:
    worktree = tree(HERE, BRANCH, ["mine.txt"], MAIN_HERE)
    checkout = tree(MAIN_HERE, "main", ["other.txt"], None)
    assert dirty_checkout(RECORD, opening(worktree, checkout)) == ["other.txt"]


def test_no_work_tree_on_main_lists_nothing() -> None:
    worktree = tree(HERE, BRANCH, ["mine.txt"], None)
    assert dirty_checkout(RECORD, opening(worktree)) == []


def test_a_work_tree_of_main_open_at_no_path_lists_nothing() -> None:
    worktree = tree(HERE, BRANCH, ["mine.txt"], MAIN_HERE)
    assert dirty_checkout(RECORD, opening(worktree)) == []


def test_a_record_outside_a_git_work_tree_lists_nothing() -> None:
    assert dirty_checkout(RECORD, opening()) == []
