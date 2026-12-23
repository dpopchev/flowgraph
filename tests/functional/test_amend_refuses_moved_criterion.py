"""The criterion of B-0259: an amend of the criteria never moves a Backlog work item silently.

The steps of the Bug end in a refusal, exit 2, naming the work item and the place its criterion
moves to, and the record is left as it was.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a paid invoice", "--when", "the user pays", "--then", "a receipt is sent")
ADD_FEATURE = [
    "add", "feature", "Pay invoices", "--criterion", "A user sees invoices",
    "--criterion", "A user pays by card", "--criterion", "A user gets receipts",
]  # fmt: skip
ADD_STORY = ["add", "story", "Mail receipts", *CRITERION, "--parent", "F-0001", "--realizes", "3"]
POINT = ["amend", "S-0001", "--realizes", "2"]
DROP_FIRST = [
    "amend", "F-0001", "--criterion", "A user pays by card", "--criterion", "A user gets receipts",
]  # fmt: skip
LINE = (
    "F-0001 cannot change its criteria: S-0001 is in backlog for criterion 2, A user pays by "
    "card -- that text moves to place 1; point it at none first, then at that place"
)


def test_the_amend_that_moves_the_criterion_is_refused_naming_it(tmp_path: Path) -> None:
    outcome = runs(tmp_path, ADD_FEATURE, ADD_STORY, POINT, DROP_FIRST)
    assert (outcome.status, LINE in outcome.err) == (2, True)


def test_the_refused_amend_leaves_the_work_item_on_its_criterion(tmp_path: Path) -> None:
    runs(tmp_path, ADD_FEATURE, ADD_STORY, POINT, DROP_FIRST)
    assert "  realizes     2  A user pays by card\n" in fgraph(["show", "S-0001"], tmp_path).out


def test_pointing_it_at_none_first_lets_the_amend_through(tmp_path: Path) -> None:
    none = ["amend", "S-0001", "--realizes", "none"]
    assert runs(tmp_path, ADD_FEATURE, ADD_STORY, POINT, none, DROP_FIRST).status == 0
