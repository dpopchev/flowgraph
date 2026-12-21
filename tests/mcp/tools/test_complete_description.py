"""The description of the tool complete names the four items it completes, in the list of tools."""

import pytest

from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed

pytestmark = pytest.mark.view


def described() -> str:
    """The description of the tool complete, as tools/list lists it."""
    listed = next(tool_listed(each) for each in SERVED if each.name == "complete")
    return " ".join(listed["description"].split())


def test_the_description_of_complete_names_the_four_items_it_completes() -> None:
    assert (
        "Complete a Task at the commit of its work, refused when its check fails, a work item "
        "once its Tasks are completed, a Feature, or a Risk by its answer and decision"
    ) in described()
