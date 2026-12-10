"""The line a removal keeps is appended after the knowledge of the work item it removes."""

from datetime import UTC, datetime

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.knowledge import DECISION, FINDING, make_knowledge_line
from flowgraph.work_item import (
    make_kind,
    make_work_item,
    make_work_item_id,
    noted_work_item,
    removed_work_item,
)

pytestmark = pytest.mark.model

CHORE = make_kind("Chore", "a", "CH")
CREATED = datetime(2026, 1, 1, tzinfo=UTC)
NOW = datetime(2026, 1, 3, tzinfo=UTC)
FOUND = make_knowledge_line(FINDING, "a finding", CREATED)
LINE = make_knowledge_line(DECISION, "filed by mistake", NOW, ("gate",), ("src/a.py",))
ITEM = make_work_item(
    make_work_item_id(CHORE, 1), "a title", make_scenario("a", "b", "c"), "", CREATED
)


def test_a_removal_given_a_line_keeps_it_after_the_knowledge_of_the_item() -> None:
    held = noted_work_item(ITEM, FOUND)
    assert removed_work_item(held, "filed by mistake", NOW, line=LINE).knowledge == (FOUND, LINE)


def test_a_removal_given_no_line_keeps_the_knowledge_as_it_was() -> None:
    held = noted_work_item(ITEM, FOUND)
    assert removed_work_item(held, "filed by mistake", NOW).knowledge == (FOUND,)
