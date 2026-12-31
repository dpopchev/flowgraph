"""B-0220: the tag a landing pushes names a commit the remote main holds.

With delivery.main = "pull-request" and delivery.tag = "close" a landing carries its record first
and tags the head of main after, as a release does (S-0336#2). With the record-pull-request left
open or its carry refused it tags nothing and names fgraph release. Run on the fakes of git and of
the tracker; no socket is opened and no token is read.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import RECORD, merging, takes_pull_requests
from tests.functional.test_land_record_open import unmerged_record
from tests.tracker.landing import CRITERION, LAND, UNCHECKED_WARNING, fgraph
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

TAGGED = '[delivery]\npush = true\nmain = "pull-request"\ntag = "close"\n'
NOT_TAGGED = (
    "v0.1.0 is not tagged: main holds commits its remote lacks"
    " -- run fgraph release --version v0.1.0"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


def landed(tmp_path: Path, repo: FakeGit, tracker: FakeTracker, refused: bool = False) -> Outcome:
    """Land S-0001 with a commit of the record beyond the remote main, as the observed has."""
    checkout = takes_pull_requests(tmp_path, repo, tracker, TAGGED)
    fgraph(["add", "story", "Another Story", *CRITERION], checkout, repo, tracker)
    if refused:
        repo.refused_pushes.add(RECORD)
    return fgraph(LAND, checkout, repo, tracker)


class TestCarried:
    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        return merging(repo)

    def test_the_tag_is_made_after_the_carry_and_pushed(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        outcome = landed(tmp_path, repo, tracker)
        lines = outcome.out.splitlines()
        head = repo.remote().heads["main"][:7]
        assert (outcome.status, lines[-3].startswith("carried "), lines[-2:]) == (
            0,
            True,
            [f"tagged v0.1.0 at {head}", "pushed v0.1.0 to origin"],
        )

    def test_the_tag_names_the_commit_the_remote_main_holds(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        landed(tmp_path, repo, tracker)
        assert repo.remote().tags["v0.1.0"].sha == repo.remote().heads["main"]


class TestLeftOpen:
    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        return unmerged_record(repo)

    def test_nothing_is_tagged_and_the_last_line_names_fgraph_release(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        outcome = landed(tmp_path, repo, tracker)
        said = (outcome.status, outcome.out.splitlines()[-1], outcome.err)
        assert said == (0, NOT_TAGGED, UNCHECKED_WARNING)

    def test_no_tag_is_made_there_or_here(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        landed(tmp_path, repo, tracker)
        assert (repo.remote().tags, repo.tags) == ({}, {})


class TestRefused:
    @pytest.fixture
    def tracker(self, repo: FakeGit) -> FakeTracker:
        return merging(repo)

    def test_nothing_is_tagged_and_the_status_is_two(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        outcome = landed(tmp_path, repo, tracker, refused=True)
        assert (outcome.status, outcome.out.splitlines()[-1], repo.tags) == (2, NOT_TAGGED, {})

    def test_the_command_it_names_tags_a_commit_the_remote_main_holds(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        landed(tmp_path, repo, tracker, refused=True)
        repo.refused_pushes.discard(RECORD)
        for argv in (["verify", "S-0001", "--yes", "ok"], ["release", "--version", "v0.1.0"]):
            fgraph(argv, repo.checkout, repo, tracker)
        assert repo.remote().tags["v0.1.0"].sha == repo.remote().heads["main"]


def test_under_the_developer_the_line_ends_with_approved(tmp_path: Path, repo: FakeGit) -> None:
    held = TAGGED + 'approver = "developer"\n'
    tracker = unmerged_record(repo)
    checkout = takes_pull_requests(tmp_path, repo, tracker, held)
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert outcome.out.splitlines()[-1] == f"{NOT_TAGGED} --approved"


def test_under_feature_close_a_landing_that_closes_no_feature_tags_nothing(
    tmp_path: Path, repo: FakeGit
) -> None:
    closing = TAGGED.replace('"close"', '"feature-close"')
    tracker = merging(repo)
    checkout = takes_pull_requests(tmp_path, repo, tracker, closing)
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (outcome.status, "tag" in outcome.out, repo.remote().tags) == (0, False, {})


def test_with_delivery_push_false_the_tag_is_made_at_the_merge_and_pushed_nowhere(
    tmp_path: Path, repo: FakeGit
) -> None:
    unpushed = '[delivery]\npush = false\nmain = "pull-request"\ntag = "close"\n'
    tracker = merging(repo)
    checkout = takes_pull_requests(tmp_path, repo, tracker, unpushed)
    outcome = fgraph(LAND, checkout, repo, tracker)
    assert (outcome.status, "tagged v0.1.0 at" in outcome.out, repo.remote().tags) == (0, True, {})
