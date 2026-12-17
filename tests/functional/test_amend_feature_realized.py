"""The criterion of amending the criteria of a Feature: a completed work item keeps its criterion.

`fgraph show` of the Feature never credits a completed work item with another criterion than the
one it was completed for: the amend that would move it is refused, exit 2, nothing written.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a shop", "--criterion", "a price", "--criterion", "a payment"]
ADD_PAY = ["add", "story", "Pay", *CRITERION, "--parent", "F-0001", "--realizes", "2"]
ADD_OTHER = ["add", "story", "Refund", *CRITERION, "--parent", "F-0001"]
ADD_TASK = ["add", "task", "a task", "--parent", "S-0001", "--output", "an output"]
STEPS = [
    ADD_FEATURE,
    ADD_PAY,
    ADD_OTHER,
    ADD_TASK,
    ["start", "F-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
    ["complete", "S-0001", "--commit", "abc1234"],
]
REFUSED = (
    "F-0001 cannot change its criteria: S-0001 is completed for criterion 2, a payment -- "
    "keep that text at place 2"
)


def amend(*criteria: str) -> list[str]:
    """The amend of F-0001 giving these criteria, with its deviation."""
    given = [part for text in criteria for part in ("--criterion", text)]
    return ["amend", "F-0001", *given, "--deviation", "the price is dropped"]


@pytest.fixture
def refused(tmp_path: Path) -> Outcome:
    return runs(tmp_path, *STEPS, amend("a payment", "a receipt"))


def test_the_amend_that_moves_the_criterion_exits_2(refused: Outcome) -> None:
    assert refused.status == 2


def test_the_amend_that_moves_the_criterion_says_the_work_item_and_the_criterion(
    refused: Outcome,
) -> None:
    assert REFUSED in refused.err


def test_show_still_credits_the_work_item_with_its_criterion(
    refused: Outcome, tmp_path: Path
) -> None:
    assert "  2  met      a payment  S-0001\n" in fgraph(["show", "F-0001"], tmp_path).out


def test_the_amend_that_adds_a_criterion_after_it_is_let_through(tmp_path: Path) -> None:
    assert runs(tmp_path, *STEPS, amend("a price", "a payment", "a receipt")).status == 0
