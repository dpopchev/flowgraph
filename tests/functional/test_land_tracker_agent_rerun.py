"""The criterion of S-0283, its rerun (decision S-0283#1): a pull request still open.

Under approver agent a landing run again while its pull request is open runs the gate, pushes
nothing, opens no second pull request, approves, completes and lands; a failing gate asks for
no approval or completion. Under approver developer it waits, as S-0282 does. Run on the fakes
of git and of the tracker, as tests/functional/test_land_tracker_approve.py does.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import AGENT, under_agent
from tests.tracker.landing import BRANCH, LAND, UNCHECKED_WARNING, URL, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker; the completion merges on the origin once the test sets the hook."""
    return FakeTracker()


@pytest.fixture
def opened(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout under approver agent once a first landing opened its pull request, whose
    completion the tracker has not merged."""
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    fgraph(LAND, checkout, repo, tracker)
    tracker.calls.clear()
    return checkout


def test_a_rerun_approves_completes_and_lands(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    tracker.merges = lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1")
    outcome = fgraph(LAND, opened, repo, tracker)
    at = repo.remote().heads["main"][:7]
    assert outcome == Outcome(
        0,
        f"approved its pull request\ncompleted its pull request\n"
        f"landed S-0001 at {at}\nrun: an action -> another\ndeleted {BRANCH} from origin\n",
        UNCHECKED_WARNING,
    )


def test_a_rerun_opens_no_second_pull_request_and_pushes_nothing(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    before = repo.remote().heads[BRANCH]
    fgraph(LAND, opened, repo, tracker)
    assert (len(tracker.asked), repo.remote().heads[BRANCH]) == (1, before)


def test_a_rerun_asks_the_tracker_to_approve_then_to_complete(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    fgraph(LAND, opened, repo, tracker)
    assert tracker.calls == ["approve", "complete"]


def test_a_rerun_whose_gate_fails_asks_for_nothing_and_leaves_it_open(
    opened: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    config = opened / ".fgraph" / "config.toml"
    agent = AGENT
    config.write_text(
        config.read_text("utf-8").replace(agent, agent + 'gate = "make check"\n'), encoding="utf-8"
    )
    repo.commit_all(opened, "chore: a gate", ".fgraph/config.toml")
    repo.track("main")
    outcome = fgraph_on_fake(
        LAND,
        opened,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_gate=lambda command, directory: 1,
    )
    shown = fgraph(["show", "S-0001"], opened, repo, tracker).out.splitlines()[1]
    assert (outcome.status != 0, tracker.calls, shown) == (
        True,
        [],
        "  bucket       in-progress",
    )


def test_under_the_developer_a_rerun_says_it_waits(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = pushed(tmp_path, repo, tracker)
    fgraph(LAND, checkout, repo, tracker)
    again = fgraph(LAND, checkout, repo, tracker)
    waits = f"its pull request {URL} is open: S-0001 waits for its merge\n"
    assert (again, tracker.calls) == (Outcome(0, waits, ""), [])
