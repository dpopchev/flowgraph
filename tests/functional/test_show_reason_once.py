"""The criterion of B-0196: fgraph show prints the reason of a removed work item once.

A work item removed with --about keeps its reason as its knowledge line with its ref, so the
text of show holds the reason under Knowledge alone. One removed with no term and no file keeps
it under reason, its one home. Run end to end through `runs` on a record in a temporary
directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

REASON = "no longer needed"
ADD_TERM = ["add", "term", "gate", "--means", "a check before a landing"]
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
REMOVED = ["remove", "S-0001", "--reason", REASON, "--about", "gate"]


def shown(record: Path) -> list[str]:
    """The lines fgraph show prints for S-0001 in the record."""
    return fgraph(["show", "S-0001"], record).out.splitlines()


def copies(lines: list[str]) -> list[str]:
    """The lines of show that hold the reason of the removal."""
    return [line for line in lines if REASON in line]


def test_show_prints_the_reason_of_a_removed_item_with_a_line_once(tmp_path: Path) -> None:
    runs(tmp_path, ADD_TERM, ADD_STORY, REMOVED)
    assert len(copies(shown(tmp_path))) == 1


def test_the_one_copy_carries_the_ref_of_its_knowledge_line(tmp_path: Path) -> None:
    runs(tmp_path, ADD_TERM, ADD_STORY, REMOVED)
    assert f"  S-0001#1  {REASON}  (about gate)" in copies(shown(tmp_path))[0]


def test_a_removed_item_with_no_line_shows_its_reason_under_reason(tmp_path: Path) -> None:
    runs(tmp_path, ADD_STORY, ["remove", "S-0001", "--reason", REASON])
    assert f"  reason       {REASON}" in shown(tmp_path)


def test_a_removed_item_with_no_line_shows_its_reason_once(tmp_path: Path) -> None:
    runs(tmp_path, ADD_STORY, ["remove", "S-0001", "--reason", REASON])
    assert len(copies(shown(tmp_path))) == 1


def test_a_later_line_that_supersedes_the_reason_keeps_it_shown_once(tmp_path: Path) -> None:
    later = ["note", "S-0001", "--decision", "a later rule", "--supersedes", "S-0001#1"]
    runs(tmp_path, ADD_TERM, ADD_STORY, REMOVED, later)
    assert len(copies(shown(tmp_path))) == 1


def test_a_superseded_reason_line_ends_with_the_ref_of_the_line_that_supersedes_it(
    tmp_path: Path,
) -> None:
    later = ["note", "S-0001", "--decision", "a later rule", "--supersedes", "S-0001#1"]
    runs(tmp_path, ADD_TERM, ADD_STORY, REMOVED, later)
    assert copies(shown(tmp_path))[0].endswith("(superseded by S-0001#2)")
