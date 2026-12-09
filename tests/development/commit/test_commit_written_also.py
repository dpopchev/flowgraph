"""The commit of a write that names files of the record it may leave unchanged, with fakes."""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Never

import pytest

from flowgraph.development.commit import Said, WorkTree, commit_written
from flowgraph.item.commands import Store, Written
from flowgraph.record import make_config

pytestmark = pytest.mark.command

ON = make_config("[development]\nenabled = true\n")
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
CONFIG_FILE = RECORD / "config.toml"
SET = Written(
    "set git.commit = true\n",
    "chore: set git.commit in the record",
    also=("config.toml",),
)
UNALSO = replace(SET, also=())


def never(*_: object) -> Never:
    """A step that a write naming no file, or one git lists nothing for, never asks for."""
    raise AssertionError("the write asks for a step it has no use for")


def store(files: Sequence[Path]) -> Store:
    """The store of a record whose last write changed those files."""
    return Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=lambda: list(files),
        restore_files=never,
    )


def work_tree(steps: list[object], listed: Sequence[str]) -> WorkTree:
    """A work tree at TOP that lists those uncommitted files and notes each commit it makes."""

    def commit_files(files: Sequence[Path], message: str) -> str:
        steps.append((list(files), message))
        return "3e9ae5c0000"

    return WorkTree(
        path=TOP,
        commit_files=commit_files,
        add_worktree=never,
        current_branch=never,
        find_branches=never,
        find_worktree=never,
        find_worktrees=never,
        uncommitted_files=lambda: list(listed),
    )


def test_a_named_file_git_lists_uncommitted_is_committed_though_no_file_changed() -> None:
    steps: list[object] = []
    said = commit_written(
        SET, store([]), RECORD, lambda _: work_tree(steps, [".fgraph/config.toml"]), ON
    )
    assert (said, steps) == (
        Said("set git.commit = true\n"),
        [([Path(".fgraph/config.toml")], "fgraph: set git.commit in the record")],
    )


def test_a_named_file_git_lists_no_uncommitted_makes_no_commit() -> None:
    steps: list[object] = []
    said = commit_written(SET, store([]), RECORD, lambda _: work_tree(steps, []), ON)
    assert (said, steps) == (Said("set git.commit = true\n"), [])


def test_a_named_file_already_among_the_changed_files_is_committed_once() -> None:
    steps: list[object] = []
    commit_written(
        SET, store([CONFIG_FILE]), RECORD, lambda _: work_tree(steps, [".fgraph/config.toml"]), ON
    )
    assert steps == [([Path(".fgraph/config.toml")], "fgraph: set git.commit in the record")]


def test_a_write_naming_no_file_never_asks_git_for_its_uncommitted_files() -> None:
    steps: list[object] = []
    tree = replace(work_tree(steps, []), uncommitted_files=never)
    assert commit_written(UNALSO, store([]), RECORD, lambda _: tree, ON) == Said(
        "set git.commit = true\n"
    )
