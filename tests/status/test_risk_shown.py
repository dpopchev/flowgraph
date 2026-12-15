"""A Risk in fgraph show: its trigger, its impact and its response, as text and as JSON."""

import json

import pytest

from flowgraph.status import show_text
from flowgraph.status.show_document import work_item_json
from flowgraph.work_item import WorkItemDetail

pytestmark = pytest.mark.view

RISK = WorkItemDetail(
    "R-0001", "it is refused", "backlog", "", [], trigger="t", impact="i1\ni2", response="watch"
)
BARE = WorkItemDetail("R-0001", "it is refused", "backlog", "", [], trigger="t", impact="i")


def test_the_text_holds_the_parts_of_a_risk_each_as_one_block() -> None:
    assert show_text(RISK) == (
        "R-0001  it is refused\n  bucket       backlog\n  trigger      t\n"
        f"  impact       i1\n{' ' * 15}i2\n  response     watch\nTasks (0)\n"
    )


def test_the_text_holds_no_response_for_none() -> None:
    assert "response" not in show_text(BARE)


def test_the_json_holds_the_kind_and_the_parts_of_a_risk() -> None:
    read = json.loads(work_item_json(BARE))
    stated = {name: part for name, part in read["criterion"].items() if part is not None}
    assert (read["kind"], stated) == ("risk", {"trigger": "t", "impact": "i"})


def test_the_json_holds_null_for_no_response() -> None:
    assert json.loads(work_item_json(BARE))["criterion"]["response"] is None
