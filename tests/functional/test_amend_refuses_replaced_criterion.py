"""The criterion of B-0264: an amend never leaves a Backlog work item on the text of another place.

The steps of the Bug end in a refusal, exit 2, naming the work item, its place and its text, and
the record is left as it was; a criterion reworded at its place is amended as before.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

ADD_FEATURE = [
    "add", "feature", "A seller is paid", "--criterion", "A seller sends an invoice",
    "--criterion", "A seller gets the money",
]  # fmt: skip
ADD_STORY = [
    "add", "story", "Invoice is sent", "--given", "a delivered order", "--when",
    "the seller sends the invoice", "--then", "the invoice is sent", "--parent", "F-0001",
    "--realizes", "1",
]  # fmt: skip
TAKE_FIRST = ["amend", "F-0001", "--criterion", "A seller gets the money"]
REWORD = ["amend", "F-0001", "--criterion", "A seller mails the invoice"]
LINE = (
    "F-0001 cannot change its criteria: S-0001 is in backlog for criterion 1, A seller sends an "
    "invoice -- that text is taken away and another takes its place; point it at none first, "
    "then at another criterion"
)


def test_the_amend_that_takes_the_criterion_away_is_refused_naming_it(tmp_path: Path) -> None:
    outcome = runs(tmp_path, ADD_FEATURE, ADD_STORY, TAKE_FIRST)
    assert (outcome.status, LINE in outcome.err) == (2, True)


def test_the_refused_amend_leaves_the_work_item_on_its_criterion(tmp_path: Path) -> None:
    runs(tmp_path, ADD_FEATURE, ADD_STORY, TAKE_FIRST)
    shown = fgraph(["show", "S-0001"], tmp_path).out
    assert "  realizes     1  A seller sends an invoice\n" in shown


def test_a_criterion_reworded_at_its_place_is_amended(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_FEATURE, ADD_STORY, REWORD).status == 0


def test_pointing_it_at_none_first_lets_the_amend_through(tmp_path: Path) -> None:
    none = ["amend", "S-0001", "--realizes", "none"]
    assert runs(tmp_path, ADD_FEATURE, ADD_STORY, none, TAKE_FIRST).status == 0
