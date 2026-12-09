"""The type of the commit of a write: fgraph when it changes only the record, with fakes."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, commit_written, record_subject
from flowgraph.item.commands import Store, Written
from flowgraph.record import make_config

pytestmark = pytest.mark.command

ON = make_config("")
TOP = Path("/src/project")
RECORD = TOP / ".fgraph"
INSIDE = Path(".fgraph/items/S-0001.toml")
OUTSIDE = Path("src/a.py")
WRITTEN = Written("added S-0001\n", "chore: add S-0001 in the record")


def test_a_chore_of_files_all_in_the_record_is_typed_fgraph() -> None:
    assert record_subject("chore: add X in the record", [INSIDE], Path(".fgraph")) == (
        "fgraph: add X in the record"
    )


def test_a_chore_with_a_file_outside_the_record_keeps_its_type() -> None:
    subject = record_subject("chore: add X", [INSIDE, OUTSIDE], Path(".fgraph"))
    assert subject == "chore: add X"


def test_a_subject_of_another_type_is_left_as_given() -> None:
    assert record_subject("feat: work", [INSIDE], Path(".fgraph")) == "feat: work"


def test_a_record_folder_of_another_name_is_read_from_the_record() -> None:
    assert record_subject("chore: add X", [Path("rec/a.toml")], Path("rec")) == "fgraph: add X"


def _commit(files: list[Path]) -> list[str]:
    messages: list[str] = []

    def commit_files(_: Sequence[Path], message: str) -> str:
        messages.append(message)
        return "abc"

    def never(*_: object) -> object:
        raise AssertionError("not asked")

    tree = WorkTree(
        path=TOP,
        commit_files=commit_files,
        add_worktree=never,  # type: ignore[arg-type]
        current_branch=never,  # type: ignore[arg-type]
        find_branches=never,  # type: ignore[arg-type]
        find_worktree=never,  # type: ignore[arg-type]
        find_worktrees=never,  # type: ignore[arg-type]
    )
    store = Store(
        find_work_item_rows=never,  # type: ignore[arg-type]
        load_work_item=never,  # type: ignore[arg-type]
        find_work_item_detail=never,  # type: ignore[arg-type]
        find_task_ids=never,  # type: ignore[arg-type]
        save_work_item=never,  # type: ignore[arg-type]
        load_queue=never,  # type: ignore[arg-type]
        save_queue=never,  # type: ignore[arg-type]
        find_changed_files=lambda: [TOP / f for f in files],
        restore_files=lambda: None,
    )
    commit_written(WRITTEN, store, RECORD, lambda _: tree, ON)
    return messages


def test_commit_written_types_a_record_only_commit_fgraph() -> None:
    assert _commit([INSIDE]) == ["fgraph: add S-0001 in the record"]


def test_commit_written_keeps_chore_with_a_file_outside_the_record() -> None:
    assert _commit([INSIDE, OUTSIDE]) == ["chore: add S-0001 in the record"]
