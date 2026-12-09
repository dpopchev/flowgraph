"""The commit of T-0001 names on its warning each file it leaves out for another open Task (B-0125).

The fake work tree answers uncommitted_files with a list and keeps what commit_files is given.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.commit_task import commit_task
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    make_work_item,
    started_task,
    started_work_item,
    work_item_row,
)

pytestmark = pytest.mark.command

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"
SHA = "3e9ae5c"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
DESCRIPTION = "Files: src/a.py (a field f: Callable[[], list[str]], g: int), README.md (the text)."
HELD = "fgraph: warning: README.md is named by T-0001 but left uncommitted: T-0002 owns it\n"


def two_tasks() -> WorkItemState:
    """A started Story: T-0001 started naming src/a.py and README.md, T-0002 owning README.md."""
    first = make_task(make_task_id(1), "a title", "changed: src/a.py", DESCRIPTION, CREATED, "true")
    second = make_task(make_task_id(2), "b title", "changed: README.md", "", CREATED, "true")
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    started = started_work_item(append_task(append_task(story, first), second), CREATED)
    return started_task(started, make_task_id(1), CREATED)


def never(*_: object) -> Never:
    """A read or a step that the test never reaches."""
    raise AssertionError("the commit asks nothing here")


def holding(item: WorkItemState) -> Store:
    """The store of a record holding that Story alone."""
    return Store(
        find_work_item_rows=lambda kind: [work_item_row(item)] if kind == STORY else [],
        load_work_item=lambda _: item,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def work_tree(changed: list[str], given: list[Sequence[Path]]) -> WorkTree:
    """A work tree at HERE with those files changed, keeping the files commit_files is given."""

    def commit_files(files: Sequence[Path], _: str) -> str:
        given.append(files)
        return SHA

    return WorkTree(
        path=HERE,
        commit_files=commit_files,
        add_worktree=never,
        current_branch=lambda: "wi/S-0001-a",
        find_branches=never,
        find_worktree=lambda _: None,
        find_worktrees=never,
        uncommitted_files=lambda: changed,
    )


def commit_both(given: list[Sequence[Path]]) -> Said:
    """The commit of T-0001 with src/a.py and README.md both changed."""
    tree = work_tree(["src/a.py", "README.md"], given)
    return commit_task("T-0001", "fix: a change", holding(two_tasks()), RECORD, lambda _: tree)


def test_the_warning_names_the_file_left_out_and_the_task_that_owns_it() -> None:
    assert commit_both([]).warning == HELD


def test_the_commit_holds_the_file_that_no_other_task_owns_alone() -> None:
    given: list[Sequence[Path]] = []
    commit_both(given)
    assert given == [[Path("src/a.py")]]
