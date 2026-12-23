"""The last push of main of a landing, refused by a policy of the remote: the lines of the landing
are kept, the case and the key are named on a line of their own, and the status is 2; another
refusal raises as before."""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.command.land import land_item
from flowgraph.criterion import make_commit, make_scenario
from flowgraph.development.commit import LandingSteps, Said, WorkTree
from flowgraph.development.gate import RunGate
from flowgraph.development.git import GitError
from flowgraph.record import make_config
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
PUSHED = make_config(f"{DEVELOPMENT}[delivery]\npush = true\n{INSTALL}")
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
POLICY = (
    "git push --quiet origin refs/heads/main:refs/heads/main failed: "
    "remote: TF402455: Pushes to this branch require a pull request."
)
OTHER = "git push --quiet origin refs/heads/main:refs/heads/main failed: rejected"
LINE = (
    'origin takes changes of main by pull request alone: set delivery.main = "pull-request", '
    'development.merge = "pull-request" and tracker.name with fgraph config set, '
    "then run fgraph record push"
)
LANDED = "landed S-0001 at 3e9ae5c\nrun: b -> c\npushed main to origin\n"
INSTALLED = "installed: make install passed\n"
HAND = "run git push origin refs/heads/main:refs/heads/main"
IS_LANDED = "S-0001 is landed at 3e9ae5c, main is not pushed"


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


def refused_after_first(message: str) -> Callable[[str], str]:
    """A push of main that the remote takes the first time and refuses with that message after."""
    pushes: list[str] = []

    def push(branch: str) -> str:
        pushes.append(branch)
        if len(pushes) > 1:
            raise GitError(message)
        return "origin"

    return push


def work_tree(steps: list[object], push: Callable[[str], str]) -> WorkTree:
    """A work tree at TOP on main holding BRANCH; it notes each step it takes."""

    def commit_files(files: Sequence[Path], message: str) -> str:
        steps.append(("commit", message))
        return "0000000"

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
            publish=lambda branch, beside: "origin",
        ),
    )


def installing(steps: list[object]) -> RunGate:
    """A runner that notes the command it runs and where, and passes."""

    def run(command: str, directory: Path) -> int:
        steps.append(("install", command, directory))
        return 0

    return run


def land(message: str) -> Said:
    """Land S-0001 on main, whose last push the remote refuses with that message."""
    steps: list[object] = []
    return land_item(
        "S-0001",
        "feat: land the Story",
        store([]),
        lambda: NOW,
        RECORD,
        lambda _: work_tree(steps, refused_after_first(message)),
        PUSHED,
        installing(steps),
    )


def test_a_policy_refusal_of_the_last_push_keeps_the_lines_of_the_landing() -> None:
    assert land(POLICY).out == f"{LANDED}{INSTALLED}"


def test_a_policy_refusal_of_the_last_push_ends_with_the_status_2() -> None:
    assert land(POLICY).status == 2


def test_a_policy_refusal_of_the_last_push_names_the_case_and_the_key_on_its_own_line() -> None:
    assert land(POLICY).warning == f"fgraph: error: {POLICY} -- {IS_LANDED}\n{LINE}\n"


def test_a_policy_refusal_of_the_last_push_does_not_tell_to_run_git_push() -> None:
    assert HAND not in land(POLICY).warning


def test_another_refusal_of_the_last_push_keeps_the_lines_and_names_no_key() -> None:
    said = land(OTHER)
    assert (said.out, said.status, said.warning) == (
        f"{LANDED}{INSTALLED}",
        2,
        f"fgraph: error: {OTHER} -- {IS_LANDED} -- {HAND}\n",
    )
