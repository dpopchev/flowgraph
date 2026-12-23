"""B-0260: a started Risk is refused a criterion to realize, as a Risk in Backlog is.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import runs

pytestmark = pytest.mark.functional

ADD_FEATURE = ["add", "feature", "Invoices are paid", "--criterion", "a sent"]
ADD_RISK = ["add", "risk", "A late fee", "--trigger", "a late invoice", "--impact", "a dispute"]
UNDER = ["--parent", "F-0001"]
ADD_TASK = ["add", "task", "Watch it", "--parent", "R-0001", "--output", "a note"]
REALIZES = ["amend", "R-0001", "--realizes", "1", "--deviation", "the risk names a criterion"]


def test_a_started_risk_amended_to_realize_a_criterion_is_refused(tmp_path: Path) -> None:
    outcome = runs(
        tmp_path, ADD_FEATURE, [*ADD_RISK, *UNDER], ADD_TASK, ["start", "R-0001"], REALIZES
    )
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: R-0001 has no realizes: a Risk realizes no criterion"],
    )
