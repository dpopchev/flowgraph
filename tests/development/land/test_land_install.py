"""The install ending a landing: run after the work item completes, kept as a progress line."""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.command.land import land_item
from flowgraph.criterion import make_commit, make_scenario
from flowgraph.development.commit import LandingSteps, Said, WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.record import Config, make_config
from flowgraph.store.store import Store
from flowgraph.story import make_story, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    started_work_item,
    with_completed_task,
    with_started_task,
)

pytestmark = pytest.mark.command

DEVELOPMENT = "[development]\nenabled = true\n"
INSTALL = 'install = "make install"\n'
INSTALLED = make_config(f"{DEVELOPMENT}[delivery]\n{INSTALL}")
PUSHED = make_config(f"{DEVELOPMENT}[delivery]\npush = true\n{INSTALL}")
UNSET = make_config(DEVELOPMENT)
AT_RELEASE = make_config(f'{DEVELOPMENT}[delivery]\n{INSTALL}install_at = "release"\n')
PULL_REQUEST = make_config(f'{DEVELOPMENT}merge = "pull-request"\n[delivery]\n{INSTALL}')
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
FILE = RECORD / "items" / "S-0001.toml"
BRANCH = "wi/S-0001-a-slug"
WORKTREE = Path("/src/project.worktrees/S-0001-a-slug")
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
NOW = datetime(2026, 1, 3, tzinfo=UTC)
TASK = make_task(make_task_id(1), "a task", "an output", "", CREATED)
STORY = make_story(make_story_id(1), "a title", make_scenario("a", "b", "c"), "", CREATED)
OPEN = with_started_task(started_work_item(append_task(STORY, TASK), NOW), make_task_id(1), NOW)
READY = with_completed_task(OPEN, make_task_id(1), NOW, make_commit("abc1234"))
COMPLETE = ("commit", "fgraph: complete S-0001 in the record")
NOTE = ("commit", "fgraph: note the install of S-0001")
RUN = ("install", "make install", TOP)
LANDED = "landed S-0001 at 3e9ae5c\nrun: b -> c\n"


def never(*_: object) -> Never:
    """A read or a write of the record that a landing never asks for."""
    raise AssertionError("a landing loads the work item, saves it and names its file")


def store(saved: list[WorkItemState]) -> Store:
    """The store of a record holding the ready work item; its saves are kept."""
    return Store(
        find_work_item_rows=never,
        load_work_item=lambda _: READY,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=saved.append,
        load_queue=never,
        save_queue=never,
        find_changed_files=lambda: [FILE],
        restore_files=lambda: None,
    )


def work_tree(steps: list[object]) -> WorkTree:
    """A work tree at TOP on main holding BRANCH; it notes each step it takes."""

    def commit_files(files: Sequence[Path], message: str) -> str:
        steps.append(("commit", message))
        return "0000000"

    def push(branch: str) -> str:
        steps.append(("push", branch))
        return "origin"

    return WorkTree(
        path=TOP,
        commit_files=commit_files,
        add_worktree=never,
        current_branch=lambda: "main",
        find_branches=lambda _: [BRANCH],
        find_worktree=lambda _: WORKTREE,
        find_worktrees=never,
        landing=LandingSteps(
            merge=lambda branch: steps.append(("merge", branch)),
            abort_merge=lambda: steps.append("abort merge"),
            commit_merge=lambda _: "3e9ae5c",
            commit_squash=never,
            can_fast_forward=never,
            fast_forward=never,
            remove_worktree=lambda path: steps.append(("remove worktree", path)),
            delete_branch=lambda branch: steps.append(("delete branch", branch)),
            delete_unmerged_branch=never,
            push=push,
            upstream=lambda _: ("origin", "refs/heads/main"),
            publish=lambda branch, beside: steps.append(("publish", branch, beside)) or "origin",
        ),
    )


def installing(steps: list[object], status: int = 0) -> RunGate:
    """A runner that notes the command it runs and where, and exits with that status."""

    def run(command: str, directory: Path) -> int:
        steps.append(("install", command, directory))
        return status

    return run


def land(
    steps: list[object],
    config: Config = INSTALLED,
    status: int = 0,
    saved: list[WorkItemState] | None = None,
    message: str | None = "feat: land the Story",
) -> Said:
    """Land S-0001 on main, the development on, its install exiting with that status."""
    kept = [] if saved is None else saved
    return land_item(
        "S-0001",
        message,
        store(kept),
        lambda: NOW,
        RECORD,
        lambda _: work_tree(steps),
        config,
        installing(steps, status),
    )


def test_the_install_runs_after_the_work_item_is_completed() -> None:
    steps: list[object] = []
    land(steps)
    assert steps.index(RUN) > steps.index(COMPLETE)


def test_the_install_runs_after_the_worktree_is_removed() -> None:
    steps: list[object] = []
    land(steps)
    assert steps.index(RUN) > steps.index(("remove worktree", WORKTREE))


def test_the_line_of_the_install_is_the_last_line_of_the_output() -> None:
    assert land([]).out == f"{LANDED}installed: make install passed\n"


def test_a_failing_install_leaves_the_landing_whole() -> None:
    assert land([], status=3).out == LANDED


def test_a_failing_install_ends_with_the_status_2() -> None:
    assert land([], status=3).status == 2


def test_a_failing_install_warns_that_the_landing_stands() -> None:
    assert land([], status=3).warning == (
        'fgraph: error: delivery.install = "make install" exited with status 3'
        " -- the landing stands\n"
    )


def test_a_failing_install_keeps_no_progress_line() -> None:
    saved: list[WorkItemState] = []
    land([], status=3, saved=saved)
    assert all(not item.progress for item in saved)


def test_a_pass_keeps_the_progress_line_on_the_work_item() -> None:
    saved: list[WorkItemState] = []
    land([], saved=saved)
    assert [str(line.text) for line in saved[-1].progress] == ["installed: make install"]


def test_a_pass_commits_the_progress_line_after_the_install() -> None:
    steps: list[object] = []
    land(steps)
    assert steps[-2:] == [RUN, NOTE]


def test_with_the_push_the_last_push_of_main_comes_after_the_progress_line() -> None:
    steps: list[object] = []
    land(steps, PUSHED)
    assert steps[-2:] == [NOTE, ("push", "main")]


def test_with_the_key_unset_nothing_is_run() -> None:
    steps: list[object] = []
    land(steps, UNSET)
    assert RUN not in steps


def test_with_the_key_unset_the_output_is_that_of_the_landing() -> None:
    assert land([], UNSET) == Said(LANDED)


def test_a_landing_through_a_pull_request_that_only_publishes_runs_no_install() -> None:
    steps: list[object] = []
    land(steps, PULL_REQUEST, message=None)
    assert RUN not in steps


def test_with_install_at_release_nothing_is_run() -> None:
    steps: list[object] = []
    land(steps, AT_RELEASE)
    assert RUN not in steps


def test_with_install_at_release_the_output_is_that_of_the_landing() -> None:
    assert land([], AT_RELEASE) == Said(LANDED)


def test_with_install_at_release_no_progress_line_is_kept() -> None:
    saved: list[WorkItemState] = []
    land([], AT_RELEASE, saved=saved)
    assert all(not item.progress for item in saved)
