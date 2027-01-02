"""The tools array of tools/list stays short: its compact JSON is pinned by a ceiling."""

import json

import pytest

from flowgraph.mcp.protocol import INSTRUCTIONS
from flowgraph.mcp.stdio import SERVED
from flowgraph.mcp.tools import tool_listed

pytestmark = pytest.mark.view

# 18649 of S-0230 and the 48 characters of the phrase of steps, B-0143; 18783 with B-0154
# 18887 with the about and governs of the tool land, B-0151
# 19047 with the Spike fields of the tool complete, B-0152
# 19122 with the guard of the tool amend, S-0288
# 19308 with the yes, patch and minor of the tool release, B-0160
# 19478 with the external_name of the tools add_story, add_upkeep, add_bug, add_spike and
# add_feature, S-0287
# 19550 with the approval wording of the help of --approved and of the tool land, B-0180
# 19578 with the seen on descriptions of the tools add_bug and amend, S-0302
# 19584 with the side named in the description of the tool terms, S-0307
# 19644 with the side of the tool amend, S-0308
# 19663 with the check of a Spike's Task left to fgraph in the tool add_task, S-0311
# 19706 with the title of the tool add_task named by its rule, B-0187
# 19785 with the side of the tool note, S-0312
# 19870 with the side of the tool knowledge, S-0309
# 19885 with the Spike wording of the tool amend, U-0129 (raised by 15, B-0154)
# 20061 with the category of the tools amend and terms, S-0344 (raised by 176, B-0154#2)
# 20130 with the declared relation in the tools relate and terms, S-0345 (raised by 69, B-0154#2)
# 20145 with the Spike's refusal of a check in the tool amend, B-0237 (raised by 15, B-0154#2)
# 20615 with the tools tracker_plan and tracker_drift, S-0375 (raised by 470, B-0154#2)
# 21090 with the tool tracker_pull, S-0376 (raised by 475, B-0154#2)
# 21143 with the work item and the Feature in the tool complete, S-0377 (raised by 53, B-0154#2)
# 21432 with the tool config_unset, S-0380 (raised by 289, B-0154#2)
# 21849 with the tool place, S-0381 (raised by 417, B-0154#2)
# 21938 with the argument unplaced of the tool knowledge, S-0381 (raised by 89, B-0154#2)
# 22043 with the argument domains of the tool about, S-0387 (raised by 105, B-0154#2)
# 22106 with the shapes of the argument domains of the tool about, S-0398 (raised by 63, B-0154#2)
# 22145 with the terms of a completed work item in the tool amend, B-0268 (raised by 39, B-0154#2)
# 22419 with the tool tracker_push, S-0404 (raised by 274, B-0154#2)
# 22714 with the description of external_name in the tools add_story, add_upkeep, add_bug,
# add_spike and add_feature, B-0277 (raised by 295, B-0154#2)
# 22780 with the argument external_name of the tool amend, S-0409 (raised by 66, B-0154#2)
CEILING = 22780


def test_the_compact_tools_array_is_within_its_ceiling() -> None:
    listed = json.dumps([tool_listed(tool) for tool in SERVED], separators=(",", ":"))
    assert len(listed) <= CEILING


def test_no_directory_argument_carries_a_description() -> None:
    described = [
        tool.name
        for tool in SERVED
        if "description" in tool_listed(tool)["inputSchema"]["properties"]["directory"]
    ]
    assert described == []


def test_the_instructions_say_once_the_directory_every_tool_takes() -> None:
    assert ("directory" in INSTRUCTIONS, ". " not in INSTRUCTIONS) == (True, True)


def test_the_id_of_a_move_carries_no_description() -> None:
    described = [
        tool.name
        for tool in SERVED
        if "description" in tool_listed(tool)["inputSchema"]["properties"].get("id", {})
    ]
    assert described == ["brief", "show", "about", "start", "goal"]


def test_the_instructions_say_once_the_id_a_move_takes() -> None:
    assert ("R-0001" in INSTRUCTIONS, ". " not in INSTRUCTIONS) == (True, True)
