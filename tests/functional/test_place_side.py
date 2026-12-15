"""The criterion of S-0313: fgraph place sets the side of a knowledge line already noted, once.

Run end to end through `run` on the files of a record in a temporary directory; no git is opened.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD_STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
RECORD = (
    ADD_STORY,
    ADD_STORY,
    ["add", "feature", "a feature title", "--criterion", "a developer sees it"],
    ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"],
    ["start", "S-0001"],
    ["note", "S-0001", "--finding", "the first line has no side"],
    ["note", "S-0001", "--finding", "the second line is superseded"],
    ["note", "S-0001", "--decision", "the third line supersedes", "--supersedes", "S-0001#2"],
    ["note", "S-0001", "--finding", "the fourth line has a side", "--side", "project"],
    ["note", "S-0002", "--finding", "the line of a removed story"],
    ["remove", "S-0002", "--reason", "a reason"],
    ["note", "F-0001", "--decision", "the line of a feature", "--mark", "standing"],
)
FIRST = "the first line has no side"
HELD = "the fourth line has a side"
ALREADY = "S-0001#4 holds the side project already: a side is set once"
PLACE = ["place", "S-0001#1", "--side", "process"]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of lines with no side, one with a side, a superseded one and a removed item's."""
    for argv in RECORD:
        outcome = fgraph(argv, tmp_path)
        assert outcome.status == 0, outcome.err
    return tmp_path


def lines_of(record: Path) -> list[dict[str, Any]]:
    """Every line of the record as fgraph knowledge prints it in JSON, by ref."""
    lines = json.loads(fgraph(["knowledge", "--format", "json"], record).out)["lines"]
    return sorted(lines, key=lambda line: line["ref"] or "")


def shown(ref: str, record: Path) -> dict[str, Any]:
    """The line of that ref as fgraph show prints it in JSON."""
    return json.loads(fgraph(["show", ref, "--format", "json"], record).out)


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_place_process_lists_the_line_on_the_process_and_not_on_the_project(record: Path) -> None:
    fgraph(PLACE, record)
    process = fgraph(["knowledge", "--side", "process"], record).out
    project = fgraph(["knowledge", "--side", "project"], record).out
    assert (FIRST in process, FIRST in project) == (True, False)


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_place_changes_the_side_of_the_line_and_nothing_else_of_any_line(record: Path) -> None:
    before = lines_of(record)
    outcome = fgraph(PLACE, record)
    expected = [
        {**line, "side": "process"} if line["ref"] == "S-0001#1" else line for line in before
    ]
    assert (outcome.out, lines_of(record)) == ("placed S-0001#1 on process\n", expected)


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_show_of_the_placed_line_holds_the_side_with_its_ref_kind_mark_and_text(
    record: Path,
) -> None:
    fgraph(PLACE, record)
    line = shown("S-0001#1", record)
    kept = (line["ref"], line["kind"], line["mark"], line["text"], line["side"])
    assert kept == ("S-0001#1", "finding", None, FIRST, "process")


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_the_ref_is_taken_in_any_spelling_of_its_id(record: Path) -> None:
    fgraph(["place", "s1#1", "--side", "process"], record)
    assert shown("S-0001#1", record)["side"] == "process"


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_line_of_a_feature_is_placed(record: Path) -> None:
    fgraph(["place", "F-0001#1", "--side", "project"], record)
    assert shown("F-0001#1", record)["side"] == "project"


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_line_a_later_one_supersedes_is_placed(record: Path) -> None:
    fgraph(["place", "S-0001#2", "--side", "process"], record)
    assert shown("S-0001#2", record)["side"] == "process"


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_line_of_a_removed_item_is_placed(record: Path) -> None:
    fgraph(["place", "S-0002#1", "--side", "process"], record)
    assert shown("S-0002#1", record)["side"] == "process"


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_line_that_holds_a_side_is_refused_naming_its_ref_and_its_word(record: Path) -> None:
    outcome = fgraph(["place", "S-0001#4", "--side", "process"], record)
    assert ALREADY in outcome.err


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_second_place_of_one_ref_is_refused_and_the_first_side_stays(record: Path) -> None:
    fgraph(PLACE, record)
    outcome = fgraph(["place", "S-0001#1", "--side", "project"], record)
    assert (outcome.status, shown("S-0001#1", record)["side"]) == (2, "process")


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_a_ref_the_record_lacks_is_refused_naming_fgraph_knowledge(record: Path) -> None:
    outcome = fgraph(["place", "S-0001#9", "--side", "process"], record)
    assert "S-0001#9 is no knowledge line of the record: fgraph knowledge lists" in outcome.err


@pytest.mark.xfail(strict=True, reason="fgraph place does not exist yet")
def test_another_word_than_a_side_is_refused_with_the_choices_named(
    record: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    outcome = fgraph(["place", "S-0001#1", "--side", "nothing"], record)
    last = capfd.readouterr().err.splitlines()[-1]
    assert (outcome.status, "project" in last, "process" in last) == (2, True, True)


def test_a_line_that_holds_a_side_is_refused_with_exit_2_and_nothing_is_written(
    record: Path,
) -> None:
    before = lines_of(record)
    outcome = fgraph(["place", "S-0001#4", "--side", "process"], record)
    assert (outcome.status, lines_of(record)) == (2, before)


def test_a_ref_the_record_lacks_is_refused_with_exit_2_and_nothing_is_written(
    record: Path,
) -> None:
    before = lines_of(record)
    outcome = fgraph(["place", "S-0001#9", "--side", "process"], record)
    assert (outcome.status, lines_of(record)) == (2, before)
