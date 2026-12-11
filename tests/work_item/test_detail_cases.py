"""The detail of a work item holds its cases, the same from the projection and from the file."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_cases, make_invariants
from flowgraph.story import make_story_id
from flowgraph.work_item import (
    make_work_item,
    read_work_item_detail,
    work_item_detail,
    write_work_item,
)
from flowgraph.work_item.views import CaseRow

ONE = make_story_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
CASES = make_work_item(
    ONE,
    "a title",
    make_cases("a state", "an action", [("one input", "one output"), ("an input", "an output")]),
    "",
    CREATED,
)
INVARIANTS = make_work_item(
    ONE,
    "a title",
    make_invariants("a state", "an action", ["one invariant", "another"]),
    "",
    CREATED,
)
ROWS = [CaseRow("one input", "one output"), CaseRow("an input", "an output")]

pytestmark = pytest.mark.edge


def test_the_detail_of_a_story_of_cases_holds_its_cases_as_rows() -> None:
    assert work_item_detail(CASES).cases == ROWS


def test_the_detail_read_from_the_file_holds_the_same_cases(tmp_path: Path) -> None:
    write_work_item(tmp_path, CASES)
    assert read_work_item_detail(tmp_path, ONE) == work_item_detail(CASES)


def test_the_detail_of_a_story_of_invariants_holds_no_cases(tmp_path: Path) -> None:
    write_work_item(tmp_path, INVARIANTS)
    assert (work_item_detail(INVARIANTS).cases, read_work_item_detail(tmp_path, ONE).cases) == (
        None,
        None,
    )
