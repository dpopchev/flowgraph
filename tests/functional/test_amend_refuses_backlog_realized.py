"""The criterion of B-0245: an amend takes away no criterion a Backlog or started item realizes.

A removed work item is not counted, and a criterion reworded at its place is let through. Run end
to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a shop", "--criterion", "a price", "--criterion", "a payment"]
ADD_PAY = ["add", "story", "Pay", *CRITERION, "--parent", "F-0001", "--realizes", "2"]
ADD_TASK = ["add", "task", "a task", "--parent", "S-0001", "--output", "an output"]
AMEND_BACKLOG = ["amend", "F-0001", "--criterion", "a price"]
AMEND_STARTED = ["amend", "F-0001", "--criterion", "a price", "--deviation", "the pay is dropped"]
REWORDED = ["amend", "F-0001", "--criterion", "a price", "--criterion", "a card"]
PAY_LINE = "  2  not met  a payment  S-0001\n"


def refusal_line(state: str) -> str:
    """The line the refusal prints for S-0001 realizing criterion 2 in that state."""
    return (
        "F-0001 cannot change its criteria: S-0001 is "
        f"{state} for criterion 2, a payment -- point it at another criterion first"
    )


def test_a_story_in_backlog_is_refused_naming_it(tmp_path: Path) -> None:
    outcome = runs(tmp_path, ADD_FEATURE, ADD_PAY, AMEND_BACKLOG)
    assert (outcome.status, refusal_line("in backlog") in outcome.err) == (2, True)


def test_a_refused_amend_of_a_story_in_backlog_writes_nothing(tmp_path: Path) -> None:
    runs(tmp_path, ADD_FEATURE, ADD_PAY, AMEND_BACKLOG)
    assert PAY_LINE in fgraph(["show", "F-0001"], tmp_path).out


def test_a_story_started_is_refused_naming_it(tmp_path: Path) -> None:
    outcome = runs(
        tmp_path,
        ADD_FEATURE,
        ADD_PAY,
        ADD_TASK,
        ["start", "F-0001"],
        ["start", "T-0001"],
        AMEND_STARTED,
    )
    assert (outcome.status, refusal_line("started") in outcome.err) == (2, True)


def test_a_story_started_and_blocked_is_refused_naming_it(tmp_path: Path) -> None:
    outcome = runs(
        tmp_path,
        ADD_FEATURE,
        ADD_PAY,
        ADD_TASK,
        ["start", "F-0001"],
        ["start", "T-0001"],
        ["block", "S-0001", "--reason", "waits", "--waiting-on", "the developer"],
        AMEND_STARTED,
    )
    assert (outcome.status, refusal_line("blocked") in outcome.err) == (2, True)


def test_a_removed_story_is_not_counted(tmp_path: Path) -> None:
    removed = ["remove", "S-0001", "--reason", "not needed"]
    assert runs(tmp_path, ADD_FEATURE, ADD_PAY, removed, AMEND_BACKLOG).status == 0


def test_a_criterion_reworded_at_its_place_is_let_through(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_FEATURE, ADD_PAY, REWORDED).status == 0
