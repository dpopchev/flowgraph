"""The criterion of S-0283, its second rule: a policy that refuses the approval or the completion.

The landing says which, leaves the pull request open and waits for the merge as S-0282 does,
exit 0 and the work item in progress; a token the tracker refuses is exit 2 naming the key. Run
on the fakes of git and of the tracker, as tests/functional/test_land_tracker_approve.py does.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import PolicyRefusedError, TokenRefusedError
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import under_agent
from tests.tracker.landing import BRANCH, LAND, OPENED, URL, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

WAIT = OPENED.splitlines(keepends=True)[-1]
HELD = (
    "S-0001 is not completed: a policy of the repository holds its pull request"
    " -- run fgraph land S-0001 again once the policy is met\n"
)
HEAD = f"pushed {BRANCH} to origin\nopened its pull request: {URL}\n"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def land(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> tuple[Outcome, Path]:
    """Land under approver agent on the tracker; the outcome and the checkout."""
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    return fgraph(LAND, checkout, repo, tracker), checkout


def test_a_refused_vote_is_said_and_no_completion_is_tried(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker(refuses={"approve": PolicyRefusedError("author may not vote")})
    outcome, _ = land(tmp_path, repo, tracker)
    said = f"{HEAD}its approval was refused by a policy of the repository: author may not vote\n"
    assert (outcome, tracker.calls) == (Outcome(0, said + HELD, ""), [])


def test_a_refused_completion_is_said_after_the_approval(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker(refuses={"complete": PolicyRefusedError("needs a build")})
    outcome, _ = land(tmp_path, repo, tracker)
    said = (
        f"{HEAD}approved its pull request\n"
        "its completion was refused by a policy of the repository: needs a build\n"
    )
    assert outcome == Outcome(0, said + HELD, "")


def test_a_completion_not_yet_merged_is_said_and_waited_on(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker()
    outcome, _ = land(tmp_path, repo, tracker)
    said = (
        f"{HEAD}approved its pull request\ncompleted its pull request\n"
        f"its completion is not yet merged: the pull request {URL} is open\n"
    )
    assert outcome == Outcome(0, said + WAIT, "")


def test_the_work_item_stays_in_progress_after_a_refusal(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker(refuses={"approve": PolicyRefusedError("no")})
    _, checkout = land(tmp_path, repo, tracker)
    shown = fgraph(["show", "S-0001"], checkout, repo, tracker).out.splitlines()[1]
    assert shown == "  bucket       in-progress"


@pytest.mark.parametrize("call", ["approve", "complete"])
def test_a_refused_token_exits_with_two_naming_the_key(
    tmp_path: Path, repo: FakeGit, call: str
) -> None:
    tracker = FakeTracker(refuses={call: TokenRefusedError("401")})
    outcome, _ = land(tmp_path, repo, tracker)
    assert (outcome.status, "tracker.token-file" in outcome.err) == (2, True)
