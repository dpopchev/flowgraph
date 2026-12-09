"""The criterion of S-0227: each listing of a knowledge line of a Story holds its ref and its mark.

Run end to end through `run` on a record holding a Story S-0001 under a Feature, with an open
Finding, and a standing decision that governs src/gate.py, a file a Task of the Story names.
"""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

OWN = "the story learned"
GOVERNING = "keep one gate"
FEATURE = "the feature decided"
SCRIPT: Sequence[Sequence[str]] = (
    ("add", "feature", "the feature title", "--criterion", "what the user sees"),
    (
        *("add", "story", "the story title", "--given", "a state", "--when", "an action"),
        *("--then", "another", "--parent", "F-0001", "--realizes", "1"),
    ),
    ("add", "task", "a task title", "--parent", "S-0001", "--output", "changed: src/gate.py"),
    ("note", "S-0001", "--finding", OWN, "--mark", "open"),
    (
        *("note", "S-0001", "--decision", GOVERNING, "--mark", "standing"),
        *("--governs", "src/gate.py"),
    ),
    ("note", "F-0001", "--decision", FEATURE, "--mark", "standing"),
)
# Each word of the text beside its line: kind, ref, text, mark.
OPEN_LINE = f"finding  2026-01-01 UTC  S-0001#1  {OWN}  (open)\n"
STANDING_LINE = f"decision  2026-01-01 UTC  S-0001#2  {GOVERNING}  (standing)"
FEATURE_LINE = f"decision  2026-01-01 UTC  F-0001#1  {FEATURE}  (standing)\n"


@pytest.fixture
def record(tmp_path: Path) -> Path:
    runs(tmp_path, *SCRIPT)
    return tmp_path


def printed(record: Path, *argv: str) -> str:
    return fgraph(argv, record).out


def document(record: Path, command: str) -> Any:
    return json.loads(printed(record, command, "S-0001", "--format", "json"))


@pytest.mark.parametrize("command", ["brief", "show", "about"])
def test_the_text_lists_an_open_line_with_its_ref_and_its_mark(record: Path, command: str) -> None:
    assert OPEN_LINE in printed(record, command, "S-0001")


@pytest.mark.parametrize("command", ["brief", "show", "about"])
def test_the_text_lists_a_standing_line_with_its_ref_and_its_mark(
    record: Path, command: str
) -> None:
    assert STANDING_LINE in printed(record, command, "S-0001")


def test_the_brief_lists_the_line_that_governs_with_its_ref_and_its_mark(record: Path) -> None:
    assert f"Governed by\n  {STANDING_LINE}\n" in printed(record, "brief", "S-0001")


def test_the_brief_lists_a_line_of_its_feature_with_its_ref_and_its_mark(record: Path) -> None:
    assert f"    {FEATURE_LINE}" in printed(record, "brief", "S-0001")


def test_the_json_of_the_brief_gives_its_own_lines_their_mark(record: Path) -> None:
    assert [line["mark"] for line in document(record, "brief")["knowledge"]] == ["open", "standing"]


def test_the_json_of_the_brief_gives_the_lines_of_its_feature_their_mark(record: Path) -> None:
    assert [line["mark"] for line in document(record, "brief")["feature"]["knowledge"]] == [
        "standing"
    ]


def test_the_json_of_the_brief_gives_the_line_that_governs_its_ref_and_its_mark(
    record: Path,
) -> None:
    line = document(record, "brief")["governed_by"][0]
    assert (line["ref"], line["mark"]) == ("S-0001#2", "standing")
