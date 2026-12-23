"""The commit of T-0001 commits a file that the output of T-0002, another open Task, names (B-0133).

A file only another Task names is refused unless the brief of T-0001 names it.
The fake work tree answers uncommitted_files with a list and keeps what commit_files is given.
"""

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.development.commit import WorkTree
from flowgraph.development.commit_task import CommitTaskError, commit_task
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    make_work_item,
    started_work_item,
    with_started_task,
    work_item_row,
)

pytestmark = pytest.mark.command

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"
SHA = "3e9ae5c"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
DESCRIPTION = "Files: src/a.py and README.md."
DESCRIPTION_ONLY_A = "Files: src/a.py."


def two_tasks(description: str) -> WorkItemState:
    """A started Story: T-0001 with that description, T-0002 in the Backlog naming README.md."""
    first = make_task(make_task_id(1), "a title", "changed: src/a.py", description, CREATED, "true")
    second = make_task(make_task_id(2), "b title", "changed: README.md", "", CREATED, "true")
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    started = started_work_item(append_task(append_task(story, first), second), CREATED)
    return with_started_task(started, make_task_id(1), CREATED)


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


def test_a_file_the_output_of_another_task_names_is_committed() -> None:
    given: list[Sequence[Path]] = []
    tree = work_tree(["src/a.py", "README.md"], given)
    commit_task("T-0001", "fix: a change", holding(two_tasks(DESCRIPTION)), RECORD, lambda _: tree)
    assert given == [[Path("src/a.py"), Path("README.md")]]


def test_a_file_only_another_task_names_is_refused_when_the_brief_does_not_name_it() -> None:
    said = (
        "T-0001 cannot commit: its brief does not name README.md -- nothing is committed; "
        "take each back or have the brief name it"
    )
    tree = work_tree(["src/a.py", "README.md"], [])
    with pytest.raises(CommitTaskError, match=f"^{re.escape(said)}$"):
        commit_task(
            "T-0001",
            "fix: a change",
            holding(two_tasks(DESCRIPTION_ONLY_A)),
            RECORD,
            lambda _: tree,
        )
