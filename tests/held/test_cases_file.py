"""The file of a Story stated in cases: its criterion table holds cases beside given and when."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_cases, make_scenario
from flowgraph.story import make_story_id
from flowgraph.work_item import (
    WorkItemFileError,
    make_work_item,
    read_work_item,
    write_work_item,
)

ONE = make_story_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
CASES = make_work_item(
    ONE,
    "a title",
    make_cases("a state", "an action", [("one input", "one output"), ("an input", "an output")]),
    "",
    CREATED,
)
SCENARIO = make_work_item(
    ONE, "a title", make_scenario("a state", "an action", "another state"), "", CREATED
)
FILE = Path("items") / "S-0001.toml"

pytestmark = pytest.mark.edge


def _rewritten(tmp_path: Path, old: str, new: str) -> None:
    """Rewrite the text of the file of S-0001, the old line replaced by the new."""
    path = tmp_path / FILE
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new), "utf-8")


def test_cases_are_written_as_tables_of_input_and_output_beside_given_and_when(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, CASES)
    assert tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"] == {
        "given": "a state",
        "when": "an action",
        "cases": [
            {"input": "one input", "output": "one output"},
            {"input": "an input", "output": "an output"},
        ],
    }


def test_a_story_stated_in_cases_reads_back_equal(tmp_path: Path) -> None:
    write_work_item(tmp_path, CASES)
    assert read_work_item(tmp_path, ONE) == CASES


def test_a_story_stated_as_one_state_reads_back_as_before(tmp_path: Path) -> None:
    write_work_item(tmp_path, SCENARIO)
    assert read_work_item(tmp_path, ONE) == SCENARIO


def test_a_file_with_both_then_and_cases_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, CASES)
    _rewritten(tmp_path, 'when = "an action"\n', 'when = "an action"\nthen = "another state"\n')
    with pytest.raises(WorkItemFileError, match=r"S-0001\.toml holds no Story"):
        read_work_item(tmp_path, ONE)


def test_a_case_missing_its_output_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, CASES)
    _rewritten(tmp_path, ', output = "one output"', "")
    with pytest.raises(WorkItemFileError, match=r"S-0001\.toml holds no Story"):
        read_work_item(tmp_path, ONE)


def test_a_file_of_a_single_case_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, CASES)
    _rewritten(tmp_path, '    { input = "an input", output = "an output" },\n', "")
    with pytest.raises(
        WorkItemFileError,
        match=r"S-0001\.toml holds no Story: a Then stated in cases takes 2 cases or more, not 1",
    ):
        read_work_item(tmp_path, ONE)
