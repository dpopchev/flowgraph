"""The criterion of U-0018: one fgraph status reads the rows and details of the work items once.

Run end to end on a record in a temporary directory, through the file adapters of the package,
with a store that counts its reads.
"""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run
from flowgraph.record.store import FindKindRows, FindWorkItemDetail, OpenStore, Store
from flowgraph.work_item.id import Kind, WorkItemId
from flowgraph.work_item.views import WorkItemDetail, WorkItemRow

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(
    strict=True,
    reason="U-0018: the rows are read once per Feature and the detail twice per work item",
)


def fgraph(argv: list[str], cwd: Path, open_store: OpenStore = open_files) -> int:
    """Run the command in cwd, whose record is `.fgraph/`, and return its exit status."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    return run(
        argv,
        cwd,
        Path.is_dir,
        lambda _: None,
        lambda _: None,
        open_store=open_store,
        open_git=lambda _: None,
        now=lambda: NOW,
    )


def counted(counts: dict[str, int]) -> OpenStore:
    """A store of the record whose reads of the rows and of the details add to counts."""

    def open_store(record: Path) -> Store:
        store = open_files(record)
        find_rows: FindKindRows = store.find_work_item_rows
        find_detail: FindWorkItemDetail = store.find_work_item_detail

        def rows(kind: Kind) -> list[WorkItemRow]:
            counts["rows"] += 1
            return find_rows(kind)

        def detail(item_id: WorkItemId) -> WorkItemDetail:
            counts["detail"] += 1
            return find_detail(item_id)

        return replace(store, find_work_item_rows=rows, find_work_item_detail=detail)

    return open_store


def build(cwd: Path, features: int) -> None:
    """Make a record in cwd with that many Features, each with one Story under it."""
    for number in range(1, features + 1):
        fgraph(["add", "feature", f"feature {number}", "--criterion", "a developer sees it"], cwd)
        fgraph(
            ["add", "story", f"story {number}", *CRITERION, "--parent", f"F-000{number}"],
            cwd,
        )


def reads(cwd: Path, features: int) -> dict[str, int]:
    """The reads one fgraph status makes of a record with that many Features."""
    cwd.mkdir(parents=True, exist_ok=True)
    build(cwd, features)
    counts = {"rows": 0, "detail": 0}
    fgraph(["status"], cwd, counted(counts))
    return counts


@XFAIL
def test_status_reads_the_rows_as_often_with_three_features_as_with_one(tmp_path: Path) -> None:
    assert reads(tmp_path / "three", 3)["rows"] == reads(tmp_path / "one", 1)["rows"]


@XFAIL
def test_status_reads_the_detail_of_a_work_item_once(tmp_path: Path) -> None:
    assert reads(tmp_path, 3)["detail"] == 3


def test_status_exits_with_zero_on_a_record_of_three_features(tmp_path: Path) -> None:
    build(tmp_path, 3)
    assert fgraph(["status"], tmp_path) == 0
