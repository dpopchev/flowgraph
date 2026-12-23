"""The external name of a work item: kept in its file, read into its row and detail, and moved."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_commit, make_scenario
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    WorkItemFileError,
    WorkItemState,
    append_task,
    blocked_work_item,
    completed_work_item,
    make_kind,
    make_work_item,
    make_work_item_id,
    read_work_item,
    read_work_item_detail,
    read_work_item_rows,
    removed_work_item,
    started_work_item,
    unblocked_work_item,
    with_completed_task,
    with_started_task,
    work_item_row,
    write_work_item,
)
from flowgraph.work_item.amend import Amendment, amended_work_item
from flowgraph.work_item.external_name import ExternalNameError, make_external_name

pytestmark = pytest.mark.edge

CHORE = make_kind("Chore", "a", "CH")
ITEM_ID = make_work_item_id(CHORE, 1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
ON = datetime(2026, 1, 2, 9, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
NAME = make_external_name("AB#7")
SCENARIO = make_scenario("a state", "an action", "another state")
TASK = make_task(make_task_id(3), "a task title", "an output", "", CREATED)
NAMED = replace(
    append_task(make_work_item(ITEM_ID, "a title", SCENARIO, "", CREATED), TASK),
    external_name=NAME,
)
HALF = with_started_task(started_work_item(NAMED, ON), make_task_id(3), ON)
STUCK = blocked_work_item(HALF, "no key", "developer", ON)
WHOLE = completed_work_item(with_completed_task(HALF, make_task_id(3), ON, COMMIT), ON, COMMIT)
GONE = removed_work_item(NAMED, "filed by mistake", ON)
FILE = Path("items") / "CH-0001.toml"


def test_a_blank_external_name_is_refused() -> None:
    with pytest.raises(ExternalNameError):
        make_external_name("  ")


@pytest.mark.parametrize(
    "item",
    [NAMED, HALF, STUCK, WHOLE, GONE],
    ids=["backlog", "started", "blocked", "completed", "removed"],
)
def test_a_work_item_in_any_state_keeps_its_external_name_in_its_file(
    tmp_path: Path, item: WorkItemState
) -> None:
    write_work_item(tmp_path, item)
    assert read_work_item(tmp_path, ITEM_ID).external_name == NAME


@pytest.mark.parametrize(
    "item",
    [NAMED, HALF, STUCK, WHOLE, GONE],
    ids=["backlog", "started", "blocked", "completed", "removed"],
)
def test_the_row_read_from_the_file_is_the_row_of_the_named_work_item(
    tmp_path: Path, item: WorkItemState
) -> None:
    write_work_item(tmp_path, item)
    assert read_work_item_rows(tmp_path, CHORE) == [work_item_row(item)]


def test_the_row_of_a_named_work_item_holds_its_external_name() -> None:
    assert work_item_row(NAMED).external_name == "AB#7"


def test_the_row_of_a_work_item_with_no_external_name_holds_none() -> None:
    assert work_item_row(replace(NAMED, external_name=None)).external_name is None


def test_the_detail_read_from_the_file_holds_the_external_name(tmp_path: Path) -> None:
    write_work_item(tmp_path, HALF)
    assert read_work_item_detail(tmp_path, ITEM_ID).external_name == "AB#7"


def test_the_file_holds_the_external_name_after_the_id(tmp_path: Path) -> None:
    write_work_item(tmp_path, NAMED)
    lines = (tmp_path / FILE).read_text("utf-8").splitlines()
    assert lines[1] == 'external_name = "AB#7"'


def test_a_file_with_a_blank_external_name_is_refused(tmp_path: Path) -> None:
    write_work_item(tmp_path, NAMED)
    path = tmp_path / FILE
    path.write_text(path.read_text("utf-8").replace('"AB#7"', '" "'), "utf-8")
    with pytest.raises(WorkItemFileError, match="external_name"):
        read_work_item(tmp_path, ITEM_ID)


def test_unblocking_keeps_the_external_name() -> None:
    assert unblocked_work_item(STUCK).external_name == NAME


def test_an_amend_keeps_the_external_name() -> None:
    assert amended_work_item(NAMED, Amendment(title="another title")).external_name == NAME
