"""The refusal of B-0255: a Risk that holds a Task, completed with an answer that is none of the
four, is refused with the line that names the four answers, as a Risk with no Task is.

Run end to end through `run` on the files of a record in a temporary directory, the steps of the
Bug given as they are.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

RISK = (
    "add",
    "risk",
    "The printer runs out of paper",
    "--trigger",
    "the printer stops",
    "--impact",
    "no invoice is printed",
)
TASK = (
    "add",
    "task",
    "Put paper beside the printer",
    "--parent",
    "R-0001",
    "--output",
    "paper beside it",
    "--description",
    "Changes nothing tracked",
)
CLOSE = ("complete", "R-0001", "--decision", "kept", "--answer", "maybe")
CLOSE_MITIGATED = ("complete", "R-0001", "--decision", "kept", "--answer", "mitigated")


def test_a_risk_that_holds_a_task_completed_with_none_of_the_four_names_the_four(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK, TASK)
    refused = fgraph(CLOSE, tmp_path)
    assert (refused.status, refused.out, refused.err.splitlines()[-1]) == (
        2,
        "",
        "fgraph: error: R-0001 is completed with its answer: "
        "resolved, mitigated, accepted or occurred",
    )


def test_a_risk_that_holds_a_task_completed_mitigated_before_its_task_keeps_its_line(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK, TASK)
    refused = fgraph(CLOSE_MITIGATED, tmp_path)
    assert (refused.status, refused.out, refused.err.splitlines()[-1]) == (
        2,
        "",
        "fgraph: error: R-0001 holds Tasks: only a Risk with no Task is completed from Backlog",
    )
