"""The close of a started Risk with resolved brings its counterpart in step: it is Done in the
tracker. Run on the fake of git and the fake tracker, no process and no socket (S-0327)."""

from pathlib import Path

import pytest

from tests.tracker.test_risk_moves import PUSH, RISK, TASK, held, mapped, run

pytestmark = pytest.mark.command

RECORD = pytest.mark.xfail(strict=True, reason="S-0327: the close is not written in the record yet")


@RECORD
def test_the_close_of_a_started_risk_with_an_unfinished_task_is_done_in_the_tracker(
    tmp_path: Path,
) -> None:
    repo, tracker = mapped(tmp_path)
    for argv in ([*RISK, "--complexity", "low"], TASK, PUSH, ["start", "R-0001"]):
        run(argv, repo.checkout, repo, tracker)
    close = ["complete", "R-0001", "--decision", "d", "--answer", "resolved"]
    closed = run(close, repo.checkout, repo, tracker)
    assert (closed.status, held(tracker)[0]) == (0, "Done")
