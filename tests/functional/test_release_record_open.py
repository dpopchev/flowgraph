"""The second invariant of S-0336: a release whose record-pull-request is not merged within the
wait bound tags nothing, names the pull request, and the next run tags once it is merged with no
second bump; a carry or a push of the tag refused after the bump keeps the lines said before.

Run on the fake of the port of git and the fake tracker, as test_release_record_pull.py is.
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import TrackerError
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_record_pull import (
    PULLS,
    SUBJECT,
    merging,
    release,
    taking_pull_requests,
)
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

AGAIN = ("--version", "v0.2.0")

# The repository, the tracker and what fgraph said.
Released = tuple[FakeGit, FakeTracker, Outcome]


def bumps(repo: FakeGit) -> int:
    """The commits main holds whose subject is that of the bump to 0.2.0."""
    held = {repo.heads["main"], *repo.at("main").after} - {""}
    return sum(repo.commits[sha].message.startswith(SUBJECT) for sha in held)


@pytest.fixture
def first(tmp_path: Path) -> Released:
    """A release whose record-pull-request the host does not merge within the bound."""
    repo = taking_pull_requests(tmp_path)
    tracker = FakeTracker()
    return repo, tracker, release(repo, tracker, "--yes")


class TestARecordPullRequestNotMergedInTime:
    def test_it_exits_with_zero(self, first: Released) -> None:
        assert first[2].status == 0

    def test_nothing_is_tagged(self, first: Released) -> None:
        assert "v0.2.0" not in first[0].tags

    def test_the_pull_request_is_named_with_the_command_that_tags(self, first: Released) -> None:
        assert first[2].out.splitlines()[-1] == (
            f"the record-pull-request {PULLS}/1 is open: 2 commits wait for its merge --"
            " v0.2.0 is not tagged, run fgraph release --version v0.2.0 again once it is merged"
        )


class TestTheRunAfterItIsMergedDuringIt:
    @pytest.fixture
    def again(self, first: Released) -> Released:
        repo, tracker, _ = first
        tracker.merges = lambda asked: repo.merge_on_origin(asked.source, "Merge")
        return repo, tracker, release(repo, tracker, *AGAIN)

    def test_it_exits_with_zero(self, again: Released) -> None:
        assert again[2].status == 0

    def test_it_tags_and_pushes_the_tag(self, again: Released) -> None:
        assert "v0.2.0" in again[0].remote().tags

    def test_it_makes_no_second_bump(self, again: Released) -> None:
        assert bumps(again[0]) == 1

    def test_it_takes_up_the_same_pull_request(self, again: Released) -> None:
        assert len(again[1].asked) == 1

    def test_the_tag_names_a_commit_the_remote_main_holds(self, again: Released) -> None:
        repo = again[0]
        assert repo.holds_in(repo.remote().heads["main"], repo.tags["v0.2.0"].sha)


class TestTheRunAfterItIsMergedOnTheHost:
    @pytest.fixture
    def again(self, first: Released) -> Released:
        repo, tracker, _ = first
        repo.merge_on_origin("fgraph/record", "Merge")
        return repo, tracker, release(repo, tracker, *AGAIN)

    def test_it_exits_with_zero(self, again: Released) -> None:
        assert again[2].status == 0

    def test_it_tags_and_pushes_the_tag(self, again: Released) -> None:
        assert "v0.2.0" in again[0].remote().tags

    def test_it_makes_no_second_bump(self, again: Released) -> None:
        assert bumps(again[0]) == 1

    def test_it_opens_no_second_pull_request(self, again: Released) -> None:
        assert len(again[1].asked) == 1

    def test_the_tag_names_a_commit_the_remote_main_holds(self, again: Released) -> None:
        repo = again[0]
        assert repo.holds_in(repo.remote().heads["main"], repo.tags["v0.2.0"].sha)


class TestACarryRefusedAfterTheBump:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Released:
        repo = taking_pull_requests(tmp_path)
        tracker = FakeTracker(refuses={"approve": TrackerError("the approval is refused")})
        return repo, tracker, release(repo, tracker, "--yes")

    def test_it_exits_with_2(self, refused: Released) -> None:
        assert refused[2].status == 2

    def test_it_keeps_the_line_of_the_bump(self, refused: Released) -> None:
        assert refused[2].out.startswith("bumped to 0.2.0 at ")

    def test_it_names_the_command_that_tags(self, refused: Released) -> None:
        assert refused[2].err.endswith(
            "the approval is refused -- v0.2.0 is not tagged -- run fgraph release --version"
            " v0.2.0 again\n"
        )

    def test_nothing_is_tagged(self, refused: Released) -> None:
        assert "v0.2.0" not in refused[0].tags


class TestAPushOfTheTagRefused:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Released:
        repo = taking_pull_requests(tmp_path)
        repo.remote().tags["v0.2.0"] = repo.tags["v0.1.0"]
        tracker = merging(repo)
        return repo, tracker, release(repo, tracker, "--yes")

    def test_it_exits_with_2(self, refused: Released) -> None:
        assert refused[2].status == 2

    def test_it_keeps_the_lines_of_the_carry_and_the_tag(self, refused: Released) -> None:
        tagged = refused[0].tags["v0.2.0"].sha[:7]
        assert refused[2].out.endswith(f"{PULLS}/1 at {tagged}\ntagged v0.2.0 at {tagged}\n")

    def test_it_says_the_tag_is_made_and_not_pushed(self, refused: Released) -> None:
        tagged = refused[0].tags["v0.2.0"].sha[:7]
        assert f"-- v0.2.0 is tagged at {tagged}, it is not pushed" in refused[2].err
