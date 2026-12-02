"""The lock taken across the worktrees of a repository: main's record first, then the own."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import WorkTree
from flowgraph.development.worktrees import lock_across

pytestmark = pytest.mark.view

HOME = Path("/src/project")
OTHER = Path("/src/project.worktrees/S-0001-a-slug")
BRANCH = "wi/S-0001-a-slug"


def never(*_: object) -> Never:
    """A step of git that taking the lock never asks for."""
    raise AssertionError("the lock is taken from the work tree that keeps the record")


def work_tree(on: str = BRANCH, home: Path | None = HOME) -> WorkTree:
    """The work tree at OTHER, on that branch, with main checked out at home when home is set."""
    return WorkTree(
        path=OTHER,
        commit_files=never,
        add_worktree=never,
        current_branch=lambda: on,
        find_branches=never,
        find_worktree=lambda branch: home if branch == MAIN else None,
        find_worktrees=never,
    )


def locked(work_tree: WorkTree) -> list[tuple[str, Path]]:
    """What a lock that keeps what it is asked saw: each record as taken, then as given back."""
    seen: list[tuple[str, Path]] = []

    @contextmanager
    def keeping(record: Path) -> Iterator[None]:
        seen.append(("taken", record))
        try:
            yield
        finally:
            seen.append(("given", record))

    with lock_across(keeping, OTHER / ".fgraph", lambda _: work_tree):
        pass
    return seen


def test_a_worktree_takes_the_record_of_main_then_its_own() -> None:
    taken = [record for what, record in locked(work_tree()) if what == "taken"]
    assert taken == [HOME / ".fgraph", OTHER / ".fgraph"]


def test_a_worktree_gives_back_its_own_then_the_record_of_main() -> None:
    given = [record for what, record in locked(work_tree()) if what == "given"]
    assert given == [OTHER / ".fgraph", HOME / ".fgraph"]


def test_main_takes_its_own_alone() -> None:
    main = replace(work_tree(on=MAIN), find_worktree=never)
    assert locked(main) == [("taken", OTHER / ".fgraph"), ("given", OTHER / ".fgraph")]


def test_a_record_with_no_record_of_main_takes_its_own_alone() -> None:
    assert locked(work_tree(home=None)) == [
        ("taken", OTHER / ".fgraph"),
        ("given", OTHER / ".fgraph"),
    ]
