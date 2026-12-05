"""The tool goal takes several Feature ids and runs the one goal of them all."""

from typing import Any

import pytest

from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.tools import ToolArgumentsError, command_of

pytestmark = pytest.mark.view

GOAL = next(each for each in RECORD_TOOLS if each.name == "goal")


def argv(**arguments: Any) -> list[str]:
    return command_of(GOAL, {"directory": "/src/project", **arguments}).argv


def test_two_ids_run_goal_of_both_in_the_order_given() -> None:
    assert argv(id=["F-0033", "F-0037"]) == ["goal", "F-0033", "F-0037"]


def test_two_ids_bound_to_hours_give_them_after_the_ids() -> None:
    assert argv(id=["F-0033", "F-0037"], hours="4") == ["goal", "F-0033", "F-0037", "--hours=4"]


def test_no_id_in_the_list_is_refused() -> None:
    with pytest.raises(ToolArgumentsError, match=r"^the arguments of goal are refused: id: "):
        argv(id=[])
