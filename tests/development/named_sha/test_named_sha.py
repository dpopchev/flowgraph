"""The check of the sha a completion is given: a commit must change a file its brief names.

The fake work tree answers what git answers for a sha: the files it changed. The check asks
git for nothing before the development is on, a sha is given and a started Task is found, and
it judges no brief that names no file.
"""

from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_commit, make_scenario
from flowgraph.development.commit import WorkTree
from flowgraph.development.named_sha import NoNamedFileError, check_sha_names_task
from flowgraph.record import Config, make_config
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    blocked_work_item,
    make_work_item,
    started_work_item,
    with_completed_task,
    with_started_task,
    work_item_row,
)

pytestmark = pytest.mark.command

HERE = Path("/src/project")
RECORD = HERE / ".fgraph"
SHA = "3e9ae5c"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = make_config("[development]\nenabled = true\n")
OFF = make_config("")


def task_texts(title: str, output: str, description: str) -> WorkItemState:
    """A started Story whose one Task, T-0001, is started and holds those three texts."""
    task = make_task(make_task_id(1), title, output, description, CREATED, "make test")
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    started = started_work_item(append_task(story, task), CREATED)
    return with_started_task(started, make_task_id(1), CREATED)


STARTED = task_texts("Change src/a.py", "an output", "")


def never(*_: object) -> Never:
    """A read or a step that the check asks for in no case in which the test uses it."""
    raise AssertionError("the check asks nothing here")


def unread() -> Store:
    """A store the check never reads."""
    return Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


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


def work_tree(answer: list[str] | None) -> WorkTree:
    """A work tree at HERE whose changed_files answers that."""
    return WorkTree(
        path=HERE,
        commit_files=never,
        add_worktree=never,
        current_branch=never,
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        changed_files=lambda _: answer,
    )


def check(changed: list[str] | None, item: WorkItemState = STARTED, record: Path = RECORD) -> None:
    """Check T-0001 at the commit, which changed those files, with the development on."""
    check_sha_names_task("T-0001", SHA, holding(item), record, lambda _: work_tree(changed), ON)


def test_a_commit_changing_no_named_file_is_refused_naming_the_sha() -> None:
    with pytest.raises(
        NoNamedFileError,
        match=r"^T-0001 cannot complete: the commit 3e9ae5c changes none of the files its brief"
        r" names; its brief reads as paths: src/a.py$",
    ):
        check(["other.txt"])


def test_the_refusal_names_each_word_read_as_a_path_sorted_and_joined() -> None:
    item = task_texts(
        "Change wi/ and src/b.py", "changed: src/a.py, wi/", "a word, 1.x, and src/b.py"
    )
    with pytest.raises(
        NoNamedFileError, match=r"; its brief reads as paths: src/a.py, src/b.py, wi/$"
    ):
        check(["other.txt"], item)


def test_a_commit_changing_a_named_file_passes() -> None:
    assert check(["src/a.py"]) is None


def test_a_commit_changing_a_named_file_and_another_passes() -> None:
    assert check(["src/a.py", "other.txt"]) is None


def test_a_commit_of_the_record_alone_is_refused_when_the_brief_names_a_file() -> None:
    with pytest.raises(NoNamedFileError):
        check([".fgraph/stories/S-0001.toml"])


def test_a_commit_changing_nothing_is_refused_when_the_brief_names_a_file() -> None:
    with pytest.raises(NoNamedFileError):
        check([])


@pytest.mark.parametrize(
    "item",
    [
        task_texts("Change src/a.py", "an output", ""),
        task_texts("a title", "changed: src/a.py", ""),
        task_texts("a title", "an output", "src/a.py"),
    ],
    ids=["title", "output", "description"],
)
def test_a_file_named_by_any_text_of_the_brief_is_judged(item: WorkItemState) -> None:
    with pytest.raises(NoNamedFileError):
        check([".fgraph/x.toml"], item)


def test_a_brief_that_names_no_file_is_not_judged() -> None:
    assert check(["other.txt"], task_texts("a title", "an output", "")) is None


def test_a_file_after_out_of_bounds_is_not_named() -> None:
    item = task_texts("a title", "an output. Out of bounds: src/a.py", "")
    assert check([".fgraph/x.toml"], item) is None


@pytest.mark.parametrize(
    ("sha", "config"),
    [(SHA, OFF), ("xyz", ON)],
    ids=["development-off", "no-sha-text"],
)
def test_nothing_is_read_when_nothing_is_judged(sha: str, config: Config) -> None:
    assert check_sha_names_task("T-0001", sha, unread(), RECORD, never, config) is None


def test_a_work_tree_git_does_not_give_passes() -> None:
    assert check_sha_names_task("T-0001", SHA, holding(STARTED), RECORD, lambda _: None, ON) is None


@pytest.mark.parametrize(
    "item",
    [
        make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED),
        with_completed_task(STARTED, make_task_id(1), CREATED, make_commit("abc1234")),
        blocked_work_item(STARTED, "no key", "developer", CREATED),
    ],
    ids=["no-task", "completed", "blocked-work-item"],
)
def test_a_task_that_is_not_started_asks_git_nothing(item: WorkItemState) -> None:
    assert check_sha_names_task("T-0001", SHA, holding(item), RECORD, never, ON) is None
