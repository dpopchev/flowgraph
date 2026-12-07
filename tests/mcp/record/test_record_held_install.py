"""The held install of the record tools: config_set refuses delivery.install, the developer's."""

import re

import pytest

from flowgraph.mcp.record import RECORD_TOOLS
from flowgraph.mcp.tools import ToolArgumentsError, command_of

pytestmark = pytest.mark.view


def test_a_config_set_of_delivery_install_is_refused_as_held() -> None:
    tool = next(each for each in RECORD_TOOLS if each.name == "config_set")
    line = (
        "refused: delivery.install is the developer's to set;"
        " run `fgraph config set delivery.install VALUE` yourself"
    )
    arguments = {"directory": "/src/project", "key": "delivery.install", "value": "make install"}
    with pytest.raises(ToolArgumentsError, match="^" + re.escape(line) + "$"):
        command_of(tool, arguments)
