"""docs/reference.md quotes the refusal of a text taken away and replaced as the code prints it.

The line of a work item in Backlog is read from a run of the command in process and must stand in
the page as a line of a block; the way out of a started one is the ending of the line the test of
its run holds, and must stand in the page with its line breaks as spaces (B-0264).
"""

from pathlib import Path

import pytest

from tests.functional.command import runs
from tests.functional.test_amend_started_refuses_replaced_criterion import LINE as STARTED

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
ADD_FEATURE = [
    "add", "feature", "Pay", "--criterion", "A buyer sees a price", "--criterion", "A buyer pays",
]  # fmt: skip
ADD_STORY = [
    "add", "story", "Show", "--given", "a", "--when", "b", "--then", "c", "--parent", "F-0001",
    "--realizes", "1",
]  # fmt: skip
AMEND = ["amend", "F-0001", "--criterion", "A buyer pays"]


def test_the_line_of_a_work_item_in_backlog_stands_in_the_page_as_the_command_prints_it(
    tmp_path: Path,
) -> None:
    line = runs(tmp_path, ADD_FEATURE, ADD_STORY, AMEND).err.splitlines()[-1]
    lines = [text.removeprefix("# ") for text in REFERENCE.read_text("utf-8").splitlines()]
    assert line in lines


def test_the_way_out_of_a_started_work_item_stands_in_the_page() -> None:
    way = STARTED.split("; ", 1)[1]
    assert way in " ".join(REFERENCE.read_text("utf-8").split())
