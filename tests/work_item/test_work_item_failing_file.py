"""The file of a Bug filed with a test: its criterion table holds four keys, read back whole."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.bug import BUG
from flowgraph.criterion import make_failing
from flowgraph.work_item import (
    WorkItemFileError,
    make_work_item,
    make_work_item_id,
    read_work_item,
    write_work_item,
)

ONE = make_work_item_id(BUG, 1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
FAILING = make_work_item(
    ONE,
    "a title",
    make_failing("it fails", "it works", "tests/x.py::test_y", "fgraph 0.37.0"),
    "",
    CREATED,
)
FILE = Path("items") / "B-0001.toml"

pytestmark = pytest.mark.edge


def test_a_failing_is_written_as_a_criterion_table_of_four_keys(tmp_path: Path) -> None:
    write_work_item(tmp_path, FAILING)
    assert tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"] == {
        "observed": "it fails",
        "expected": "it works",
        "test": "tests/x.py::test_y",
        "seen_on": "fgraph 0.37.0",
    }


def test_a_work_item_with_a_failing_reads_back_whole(tmp_path: Path) -> None:
    write_work_item(tmp_path, FAILING)
    assert read_work_item(tmp_path, ONE) == FAILING


def test_a_file_holding_a_malformed_test_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, FAILING)
    path = tmp_path / FILE
    path.write_text(path.read_text("utf-8").replace("::test_y", ""), "utf-8")
    with pytest.raises(WorkItemFileError, match=r"B-0001.toml holds no Bug: a test is PATH::NAME"):
        read_work_item(tmp_path, ONE)
