"""The criterion of B-0196: fgraph show prints the decision of a landed Spike once.

The decision is kept as its knowledge line with its ref, so the text of show holds it under
Knowledge alone; a later line that supersedes it leaves it there, marked superseded. Run end
to end through `runs` on a record in a temporary directory, through the file adapters of the
package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

DECISION = "yes: one file per work item, its Tasks inside"
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_SPIKE = [
    *("add", "spike", "a spike title"),
    *("--hypothesis", "Can one file per item hold the record?"),
    *("--description", "falsified by: the check fails\nbudget: one run"),
]
ADD_TASK = ["add", "task", "a task title", "--parent", "Q-0001", "--output", "an output"]
LANDED = [
    ADD_SPIKE,
    ADD_TASK,
    ["start", "Q-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
    ["complete", "Q-0001", "--commit", "def5678", "--decision", DECISION, "--answer", "yes"],
]


def shown(record: Path) -> list[str]:
    """The lines fgraph show prints for Q-0001 in the record."""
    return fgraph(["show", "Q-0001"], record).out.splitlines()


def copies(lines: list[str]) -> list[str]:
    """The lines of show that hold the decision of the Spike."""
    return [line for line in lines if DECISION in line]


def test_show_prints_the_decision_of_a_landed_spike_once(tmp_path: Path) -> None:
    runs(tmp_path, *LANDED)
    assert len(copies(shown(tmp_path))) == 1


def test_the_one_copy_carries_the_ref_of_its_knowledge_line(tmp_path: Path) -> None:
    runs(tmp_path, *LANDED)
    assert f"  Q-0001#1  {DECISION} (answer yes)  (standing)" in copies(shown(tmp_path))[0]


def test_the_answer_stays_under_the_criterion(tmp_path: Path) -> None:
    runs(tmp_path, *LANDED)
    assert "  answer       yes" in shown(tmp_path)


def test_a_later_line_that_supersedes_it_keeps_the_decision_shown_once(tmp_path: Path) -> None:
    later = ["note", "S-0001", "--decision", "a later rule", "--supersedes", "Q-0001#1"]
    runs(tmp_path, ADD_STORY, *LANDED, later)
    assert len(copies(shown(tmp_path))) == 1


def test_a_superseded_decision_line_ends_with_the_ref_of_the_line_that_supersedes_it(
    tmp_path: Path,
) -> None:
    later = ["note", "S-0001", "--decision", "a later rule", "--supersedes", "Q-0001#1"]
    runs(tmp_path, ADD_STORY, *LANDED, later)
    assert copies(shown(tmp_path))[0].endswith("(superseded by S-0001#1)")
