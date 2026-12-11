"""The refusals of a landing through a pull request in the tracker, each before the branch is
pushed where it can be, and the landing with no tracker set, which names gh pr create.

Run end to end on the fakes of git and of the tracker, as tests/functional/test_land_tracker_open.py
does; a guard: the refusals are made by the open of the pull request.
"""

from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.tracker.port import Active, Counterpart, ExternalName, PullRequestAsked, TrackerError
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_land_tracker_open import (
    BRANCH,
    DEVELOPMENT,
    LAND,
    PULL,
    fgraph,
    pushed,
)
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional


@dataclass
class CreatesNone(FakeTracker):
    """A tracker that refuses to create a counterpart, so no item of the record is named."""

    def create(self, counterpart: Counterpart) -> ExternalName:
        raise TrackerError("the tracker creates no counterpart")


@dataclass
class OpensNone(FakeTracker):
    """A tracker that refuses to open a pull request."""

    def open_pull_request(self, asked: PullRequestAsked) -> Active:
        raise TrackerError("the tracker refused the pull request")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status and the last line of the error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def test_a_work_item_with_no_external_name_exits_with_two_naming_the_push(
    tmp_path: Path, repo: FakeGit
) -> None:
    checkout = pushed(tmp_path, repo, CreatesNone())
    outcome = fgraph(LAND, checkout, repo, FakeTracker())
    assert (*last_error(outcome), BRANCH in repo.remote().heads) == (
        2,
        "fgraph: error: S-0001 cannot land through a pull request: it has no counterpart in the"
        " tracker -- run fgraph tracker push first",
        False,
    )


def test_a_remote_not_of_azure_devops_exits_with_two_saying_it_without_its_user(
    tmp_path: Path, repo: FakeGit
) -> None:
    tracker = FakeTracker()
    checkout = pushed(tmp_path, repo, tracker)
    repo.remote().url = "https://someone:secret@github.com/org/repo.git"
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (*last_error(outcome), BRANCH in repo.remote().heads) == (
        2,
        "fgraph: error: the remote main tracks, https://github.com/org/repo.git, is no git"
        " repository of Azure DevOps: a pull request is opened in one alone",
        False,
    )


def test_a_missing_token_file_exits_with_two_naming_the_key(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker()
    checkout = pushed(tmp_path, repo, tracker)
    (tmp_path / "token.txt").unlink()
    outcome = fgraph(LAND, checkout, repo, tracker)
    said = outcome.err.splitlines()[-1]
    assert (outcome.status, "tracker.token-file" in said, BRANCH in repo.remote().heads) == (
        2,
        True,
        False,
    )


class TestATrackerThatRefusesTheOpen:
    @pytest.fixture
    def checkout(self, tmp_path: Path, repo: FakeGit) -> Path:
        return pushed(tmp_path, repo, FakeTracker())

    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(LAND, checkout, repo, OpensNone())

    def test_land_exits_with_two_naming_the_refusal(self, refused: Outcome) -> None:
        assert last_error(refused) == (
            2,
            "fgraph: error: the tracker refused the pull request",
        )

    def test_the_story_stays_in_progress(
        self, refused: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "S-0001"], checkout, repo, FakeTracker()).out.splitlines()[1]
        assert shown == "  bucket       in-progress"


def test_a_landing_with_no_tracker_set_names_gh_pr_create(tmp_path: Path, repo: FakeGit) -> None:
    tracker = FakeTracker()
    checkout = pushed(tmp_path, repo, tracker)
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(f"{DEVELOPMENT}{PULL.replace('developer', 'agent')}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set no tracker", ".fgraph/config.toml")
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert outcome == Outcome(
        0,
        f"pushed {BRANCH} to origin\n"
        f"open its pull request: gh pr create --base main --head {BRANCH}\n"
        "S-0001 is not completed: run fgraph land S-0001 again once main holds its pull request"
        " merged\n",
        "",
    )
