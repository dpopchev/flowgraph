"""The file of a work item is named by its id: a file named for another id is refused when read."""

import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.work_item import (
    WorkItemFileError,
    make_kind,
    make_work_item,
    make_work_item_id,
    read_task_ids,
    read_work_item,
    read_work_item_detail,
    read_work_item_rows,
    write_work_item,
)

pytestmark = pytest.mark.edge

CHORE = make_kind("Chore", "a", "CH")
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
SCENARIO = make_scenario("a state", "an action", "another state")
BARE = make_work_item(make_work_item_id(CHORE, 1), "a title", SCENARIO, "", CREATED)
THIRD = make_work_item_id(CHORE, 3)
REFUSED = r"CH-0003\.toml holds no Chore: its id is CH-0001, not CH-0003$"


def copied(record: Path) -> None:
    """Write BARE in the record, then copy its file to the name of the third Chore."""
    write_work_item(record, BARE)
    shutil.copyfile(record / "items" / "CH-0001.toml", record / "items" / "CH-0003.toml")


def test_the_rows_of_a_kind_refuse_a_file_named_for_another_id(tmp_path: Path) -> None:
    copied(tmp_path)
    with pytest.raises(WorkItemFileError, match=REFUSED):
        read_work_item_rows(tmp_path, CHORE)


def test_the_task_ids_of_a_kind_refuse_a_file_named_for_another_id(tmp_path: Path) -> None:
    copied(tmp_path)
    with pytest.raises(WorkItemFileError, match=REFUSED):
        read_task_ids(tmp_path, CHORE)


def test_a_work_item_refuses_a_file_named_for_another_id(tmp_path: Path) -> None:
    copied(tmp_path)
    with pytest.raises(WorkItemFileError, match=REFUSED):
        read_work_item(tmp_path, THIRD)


def test_a_work_item_detail_refuses_a_file_named_for_another_id(tmp_path: Path) -> None:
    copied(tmp_path)
    with pytest.raises(WorkItemFileError, match=REFUSED):
        read_work_item_detail(tmp_path, THIRD)


def test_a_work_item_written_over_its_own_file_is_not_compared_with_the_name_beside(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, BARE)
    write_work_item(tmp_path, BARE)
    assert read_work_item(tmp_path, BARE.id) == BARE
