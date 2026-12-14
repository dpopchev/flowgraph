"""The criterion of B-0180: the help of land and the tool land say the approval of a landing is given on the command line alone, or by a pull request's merge.

The help runs through `run` in a directory that holds no record: the help of a command needs none.
"""

from pathlib import Path

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

PHRASES = ["given on the command line alone", "pull request"]


@pytest.mark.xfail(
    strict=True, reason="B-0180: the help of --approved does not say it yet"
)
def test_the_help_of_land_says_where_the_approval_of_a_landing_is_given() -> None:
    outcome: Outcome = fgraph(
        ["land", "--help"], Path("/work"), record=False, is_dir=lambda _: False
    )
    joined = " ".join(outcome.out.split())
    assert outcome.status == 0
    for phrase in PHRASES:
        assert phrase in joined


@pytest.mark.xfail(
    strict=True, reason="B-0180: the description of the tool land does not say it yet"
)
def test_the_tool_land_says_where_the_approval_of_a_landing_is_given() -> None:
    land = next(tool for tool in SERVED if tool.name == "land")
    description = " ".join(tool_listed(land)["description"].split())
    for phrase in PHRASES:
        assert phrase in description
