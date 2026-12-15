"""The criterion of S-0240: fgraph show REF prints one knowledge line whole, as text and as JSON.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package. The line S-0001#1 governs a file, is about a term, is standing and is superseded by
S-0001#2; about REF without --through is not changed by it.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "story", "the first title", *CRITERION],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds a state",
        "--governs",
        "src/gate.py",
        "--about",
        "gate",
        "--mark",
        "standing",
    ],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds no state",
        "--governs",
        "src/gate.py",
        "--supersedes",
        "S-0001#1",
    ],
)
LINE = (
    "2026-01-01 UTC  decision  S-0001#1  the gate holds a state  (standing)  (about gate)"
    "  (governs src/gate.py)  (superseded by S-0001#2)\n"
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose S-0001#1 is governed, about gate, standing and superseded by S-0001#2."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def shown(record: Path, *argv: str) -> Outcome:
    """The run of fgraph show of the arguments in the record."""
    return fgraph(["show", *argv], record)


def document(record: Path) -> dict[str, object]:
    """The JSON line of S-0001#1 as fgraph show --format json prints it."""
    return json.loads(shown(record, "S-0001#1", "--format", "json").out)


def test_show_of_a_line_ref_prints_the_line_in_text(record: Path) -> None:
    assert shown(record, "S-0001#1").out == LINE


def test_show_of_a_line_ref_exits_with_zero(record: Path) -> None:
    assert shown(record, "S-0001#1").status == 0


def test_show_of_a_line_ref_reads_a_ref_in_any_spelling_of_its_id(record: Path) -> None:
    assert shown(record, "s1#1").out == LINE


def test_show_of_a_line_ref_in_json_holds_the_keys_of_the_knowledge_line(record: Path) -> None:
    keys = {
        "about",
        "governs",
        "item",
        "kind",
        "mark",
        "noted",
        "ref",
        "side",
        "superseded_by",
        "supersedes",
        "text",
    }
    assert set(document(record)) == keys


def test_show_of_a_line_ref_in_json_names_the_line_that_supersedes_it(record: Path) -> None:
    assert document(record)["superseded_by"] == ["S-0001#2"]


def test_show_of_a_line_ref_in_json_names_its_mark(record: Path) -> None:
    assert document(record)["mark"] == "standing"


def test_show_of_a_line_ref_unknown_to_the_record_exits_with_two(record: Path) -> None:
    assert shown(record, "S-0001#9").status == 2


def test_show_of_a_line_ref_unknown_to_the_record_names_fgraph_knowledge(record: Path) -> None:
    named = "fgraph knowledge lists each line with its ref"
    assert shown(record, "S-0001#9").err.splitlines()[-1].endswith(named)


def test_show_of_a_line_ref_in_a_format_that_is_none_exits_with_two(record: Path) -> None:
    assert shown(record, "S-0001#1", "--format", "yaml").status == 2


def test_about_of_a_line_ref_without_through_still_exits_with_two(record: Path) -> None:
    assert fgraph(["about", "S-0001#1"], record).status == 2
