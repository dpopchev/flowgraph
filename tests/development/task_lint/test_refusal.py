"""The lint of a completion (B-0127): the files a Task's commit changed go to development.lint.

The fake work tree answers the files the commit changed; the fake runner records the command and
the directory it is given and answers a status and an output.
"""

from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.development.commit import WorkTree
from flowgraph.development.task_check import TaskCheckError
from flowgraph.development.task_lint import LAST_LINES, check_task_lint
from flowgraph.record import Config, make_config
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

SHA = "3e9ae5c"
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
ON = make_config('[development]\nenabled = true\nlint = "ruff check"\n')
UNSET = make_config("[development]\nenabled = true\n")
OFF = make_config('[development]\nlint = "ruff check"\n')


def started_with_check() -> WorkItemState:
    """A started Story whose one Task, T-0001, is started."""
    task = make_task(make_task_id(1), "a task", "an output", "", CREATED, "make test")
    story = make_work_item(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
    started = started_work_item(append_task(story, task), CREATED)
    return with_started_task(started, make_task_id(1), CREATED)


STARTED = started_with_check()


def never(*_: object) -> Never:
    """A read or a step that the check asks for in no case in which the test uses it."""
    raise AssertionError("the check asks nothing here")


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


def work_tree(top: Path, changed: list[str] | None) -> WorkTree:
    """A work tree at top whose changed_files answers that."""
    return WorkTree(
        path=top,
        commit_files=never,
        add_worktree=never,
        current_branch=never,
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        changed_files=lambda sha: changed,
    )


def linted(
    top: Path,
    changed: list[str] | None,
    status: int = 0,
    output: str = "",
    config: Config = ON,
) -> list[tuple[str, Path]]:
    """The runs the check asked for, the runner answering that status and that output."""
    runs: list[tuple[str, Path]] = []

    def run(command: str, directory: Path) -> tuple[int, str]:
        runs.append((command, directory))
        return status, output

    check_task_lint(
        "T-0001",
        SHA,
        holding(STARTED),
        top / ".fgraph",
        lambda _: work_tree(top, changed),
        config,
        top,
        run,
    )
    return runs


def written(top: Path, *names: str) -> None:
    """Write each file under top."""
    for name in names:
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text("x = 1\n", encoding="utf-8")


def test_the_files_changed_are_appended_to_the_command_in_the_top_of_the_tree(
    tmp_path: Path,
) -> None:
    written(tmp_path, "src/a.py", "src/b c.py")
    assert linted(tmp_path, ["src/a.py", "src/b c.py"]) == [
        ("ruff check src/a.py 'src/b c.py'", tmp_path)
    ]


def test_a_non_zero_status_is_refused_naming_the_task_the_command_and_the_status(
    tmp_path: Path,
) -> None:
    written(tmp_path, "a.py")
    with pytest.raises(
        TaskCheckError,
        match=r'^T-0001 cannot complete: development.lint = "ruff check" exited with status 3\n'
        r"E501$",
    ):
        linted(tmp_path, ["a.py"], status=3, output="E501\n")


def test_only_the_last_lines_of_the_output_are_said(tmp_path: Path) -> None:
    written(tmp_path, "a.py")
    output = "".join(f"line {number}\n" for number in range(LAST_LINES + 5))
    with pytest.raises(TaskCheckError, match=r"(?s)\nline 5\n.*line 14$") as refused:
        linted(tmp_path, ["a.py"], status=1, output=output)
    assert len(str(refused.value).splitlines()) == LAST_LINES + 1


def test_a_passing_lint_is_run_once_and_refuses_nothing(tmp_path: Path) -> None:
    written(tmp_path, "a.py")
    assert linted(tmp_path, ["a.py"], output="all good\n") == [("ruff check a.py", tmp_path)]


def test_a_file_the_commit_deleted_is_not_given(tmp_path: Path) -> None:
    written(tmp_path, "kept.py")
    assert linted(tmp_path, ["gone.py", "kept.py"]) == [("ruff check kept.py", tmp_path)]


def test_a_file_of_the_record_is_not_given(tmp_path: Path) -> None:
    written(tmp_path, ".fgraph/stories/S-0001.toml")
    assert linted(tmp_path, [".fgraph/stories/S-0001.toml"]) == []


@pytest.mark.parametrize("changed", [[], None], ids=["no-file", "no-answer"])
def test_a_commit_with_no_file_runs_nothing(tmp_path: Path, changed: list[str] | None) -> None:
    assert linted(tmp_path, changed) == []


def test_a_record_with_no_lint_runs_nothing(tmp_path: Path) -> None:
    written(tmp_path, "a.py")
    assert linted(tmp_path, ["a.py"], status=1, config=UNSET) == []


def test_the_development_off_runs_nothing(tmp_path: Path) -> None:
    written(tmp_path, "a.py")
    assert linted(tmp_path, ["a.py"], status=1, config=OFF) == []
