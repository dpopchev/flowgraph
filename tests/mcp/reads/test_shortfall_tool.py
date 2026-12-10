"""The tool shortfall of fgraph mcp: the command it runs, and the arguments refused."""

from pathlib import Path

import pytest

from flowgraph.mcp.reads import SHORTFALL
from flowgraph.mcp.tools import Command, ToolArgumentsError, command_of

pytestmark = pytest.mark.view

DIRECTORY = Path("/src/project")


def test_the_command_of_shortfall_is_its_command_with_json() -> None:
    assert command_of(SHORTFALL, {"directory": str(DIRECTORY)}) == Command(
        DIRECTORY, ["shortfall", "--format", "json"]
    )


def test_shortfall_given_an_id_is_refused() -> None:
    message = "^the arguments of shortfall are refused: id: Extra inputs are not permitted$"
    with pytest.raises(ToolArgumentsError, match=message):
        command_of(SHORTFALL, {"directory": str(DIRECTORY), "id": "S-0001"})
