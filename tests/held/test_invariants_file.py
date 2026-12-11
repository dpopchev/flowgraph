"""The file of a Story stated in invariants: its criterion table holds invariants beside given and
when, and the key rules is still read."""

import tomllib
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.criterion import make_invariants, make_scenario
from flowgraph.story import make_story_id
from flowgraph.work_item import (
    WorkItemFileError,
    make_work_item,
    read_work_item,
    write_work_item,
)

ONE = make_story_id(1)
CREATED = datetime(2026, 1, 1, 12, 30, 15, tzinfo=UTC)
INVARIANTS = make_work_item(
    ONE,
    "a title",
    make_invariants("a state", "an action", ["one invariant", "another invariant"]),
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


def test_invariants_are_written_under_the_key_invariants_beside_given_and_when(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, INVARIANTS)
    assert tomllib.loads((tmp_path / FILE).read_text("utf-8"))["criterion"] == {
        "given": "a state",
        "when": "an action",
        "invariants": ["one invariant", "another invariant"],
    }


def test_a_story_stated_in_invariants_reads_back_equal(tmp_path: Path) -> None:
    write_work_item(tmp_path, INVARIANTS)
    assert read_work_item(tmp_path, ONE) == INVARIANTS


def test_a_story_stated_in_rules_under_the_key_rules_reads_back_equal(
    tmp_path: Path,
) -> None:
    write_work_item(tmp_path, INVARIANTS)
    _rewritten(tmp_path, "invariants = [", "rules = [")
    assert read_work_item(tmp_path, ONE) == INVARIANTS


def test_a_story_stated_as_one_state_reads_back_as_before(tmp_path: Path) -> None:
    write_work_item(tmp_path, SCENARIO)
    assert read_work_item(tmp_path, ONE) == SCENARIO


def test_a_file_with_both_then_and_invariants_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, INVARIANTS)
    _rewritten(tmp_path, 'when = "an action"\n', 'when = "an action"\nthen = "another state"\n')
    with pytest.raises(WorkItemFileError, match=r"S-0001\.toml holds no Story"):
        read_work_item(tmp_path, ONE)


def test_a_file_of_a_single_invariant_is_refused_naming_the_file(tmp_path: Path) -> None:
    write_work_item(tmp_path, INVARIANTS)
    _rewritten(tmp_path, '"one invariant",', "")
    with pytest.raises(
        WorkItemFileError,
        match=(
            r"S-0001\.toml holds no Story: a Then stated in invariants takes 2 invariants "
            r"or more, not 1"
        ),
    ):
        read_work_item(tmp_path, ONE)
