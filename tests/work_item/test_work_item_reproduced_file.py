"""The file of a Bug filed with its steps: its criterion table holds four keys, read back whole."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.bug import BUG
from flowgraph.criterion import make_defect, make_reproduced
from flowgraph.work_item import (
    WorkItemFileError,
    make_work_item,
    make_work_item_id,
    read_work_item,
    write_work_item,
)

ONE = make_work_item_id(BUG, 1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
REPRODUCED = make_work_item(
    ONE,
    "a title",
    make_reproduced("it fails", "it works", "fgraph init; fgraph show X-1", "fgraph 0.37.0"),
    "",
    CREATED,
)
DEFECT = make_work_item(ONE, "a title", make_defect("it fails", "it works"), "", CREATED)
FILE = Path("items") / "B-0001.toml"

pytestmark = pytest.mark.edge


def test_a_reproduced_is_written_as_a_criterion_table_of_four_keys(tmp_path: Path) -> None:
    write_work_item(tmp_path, REPRODUCED)
    assert tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"] == {
        "observed": "it fails",
        "expected": "it works",
        "steps": "fgraph init; fgraph show X-1",
        "seen_on": "fgraph 0.37.0",
    }


def test_a_work_item_with_a_reproduced_reads_back_whole(tmp_path: Path) -> None:
    write_work_item(tmp_path, REPRODUCED)
    assert read_work_item(tmp_path, ONE) == REPRODUCED


def test_a_defect_is_written_with_its_two_keys_and_reads_back_whole(tmp_path: Path) -> None:
    write_work_item(tmp_path, DEFECT)
    table = tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"]
    assert (table, read_work_item(tmp_path, ONE)) == (
        {"observed": "it fails", "expected": "it works"},
        DEFECT,
    )


def test_a_file_holding_steps_and_no_seen_on_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, REPRODUCED)
    path = tmp_path / FILE
    kept = [line for line in path.read_text("utf-8").splitlines() if "seen_on" not in line]
    path.write_text("\n".join(kept) + "\n", "utf-8")
    with pytest.raises(WorkItemFileError, match=r"B-0001.toml"):
        read_work_item(tmp_path, ONE)
