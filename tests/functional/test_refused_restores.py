"""The criterion of B-0073: a command fgraph refuses leaves every file of the record as it was.

Completing S-0001 starts S-0002, whose save is refused after the file of S-0001 is written, so the
refusal comes after a write.
"""

from dataclasses import replace
from pathlib import Path

import pytest

from flowgraph.cli import open_files
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemState
from flowgraph.work_item.errors import WorkItemMismatchError

from .test_supersedes_cycle import files_of
from .test_write_refused import fgraph

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="B-0073: a refused command leaves the files it wrote")

BUILT = (
    ["add", "feature", "f", "--criterion", "x", "--criterion", "y"],
    [
        *("add", "story", "s", "--given", "a", "--when", "b", "--then", "c"),
        *("--parent", "F-0001", "--realizes", "1"),
    ],
    [
        *("add", "story", "s", "--given", "a", "--when", "b", "--then", "c"),
        *("--parent", "F-0001", "--realizes", "2"),
    ],
    ["add", "task", "t -> o", "--parent", "S-0001", "--output", "o"],
    ["add", "task", "t -> o", "--parent", "S-0002", "--output", "o"],
    ["start", "F-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001"],
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A Feature of two Stories each holding a Task, S-0001 started with its Task completed."""
    for argv in BUILT:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def open_refusing_second_save(record: Path) -> Store:
    """The store whose save of a work item is the real one once, then raises its mismatch error."""
    store = open_files(record)
    calls: list[None] = []

    def save(item: WorkItemState) -> None:
        calls.append(None)
        if len(calls) > 1:
            raise WorkItemMismatchError("x: the Story written reads back different")
        store.save_work_item(item)

    return replace(store, save_work_item=save)


@XFAIL
def test_a_refused_command_leaves_every_file_as_it_was(record: Path) -> None:
    held = files_of(record / ".fgraph")
    outcome = fgraph(["complete", "S-0001"], record, open_refusing_second_save)
    assert (outcome.status, files_of(record / ".fgraph")) == (2, held)
