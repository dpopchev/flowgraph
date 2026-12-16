"""A release on a main that takes pull requests alone, under the developer as approver (S-0337).

fgraph release --yes bumps, opens one record-pull-request, ends with the line that asks for its
merge and the one that names the command that tags, and exits 0, with nothing tagged, approved,
completed or waited for. That command run after the merge tags a commit the remote main holds
and makes no second bump. Run on the fake of the port of git and the fake tracker; no socket is
opened and no token of a tracker is read but the made-up one the test writes.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_record_pull import KEY, PULLS, SUBJECT, release
from tests.functional.test_release_record_pull import taking_pull_requests as taking
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

DEVELOPER = f'approver = "developer"\n{KEY}'
AGAIN = ("--version", "v0.2.0")

# The repository, the tracker and what fgraph said.
Released = tuple[FakeGit, FakeTracker, Outcome]


def bumps(repo: FakeGit) -> int:
    """The commits main holds whose subject is that of the bump to 0.2.0."""
    held = {repo.heads["main"], *repo.at("main").after} - {""}
    return sum(repo.commits[sha].message.startswith(SUBJECT) for sha in held)


@pytest.fixture
def first(tmp_path: Path) -> Released:
    """A release --yes under the developer, the pull request open."""
    repo = taking(tmp_path, DEVELOPER)
    tracker = FakeTracker()
    return repo, tracker, release(repo, tracker, "--yes")


class TestTheFirstRun:
    def test_it_exits_with_zero_and_says_nothing_on_the_error_output(self, first: Released) -> None:
        assert (first[2].status, first[2].err) == (0, "")

    def test_it_ends_with_the_line_for_the_developer_and_the_command_that_tags(
        self, first: Released
    ) -> None:
        url = f"{PULLS}/1"
        assert first[2].out.splitlines()[-2:] == [
            f"merge the record-pull-request {url} with a merge commit: a squash or a rebase leaves"
            " main holding its commits, which the next record-pull-request carries again",
            f"the record-pull-request {url} is open: 2 commits wait for its merge -- v0.2.0 is"
            " not tagged, run fgraph release --version v0.2.0 again once it is merged",
        ]

    def test_it_bumps_and_opens_one_pull_request(self, first: Released) -> None:
        assert (bumps(first[0]), len(first[1].asked)) == (1, 1)

    def test_nothing_is_tagged_approved_or_completed(self, first: Released) -> None:
        assert ("v0.2.0" in first[0].tags, first[1].calls) == (False, [])


class TestTheRunAfterTheMerge:
    @pytest.fixture
    def again(self, first: Released) -> Released:
        repo, tracker, _ = first
        repo.merge_on_origin("fgraph/record", "Merge")
        return repo, tracker, release(repo, tracker, *AGAIN)

    def test_it_exits_with_zero(self, again: Released) -> None:
        assert again[2].status == 0

    def test_it_tags_a_commit_the_remote_main_holds(self, again: Released) -> None:
        repo = again[0]
        assert repo.holds_in(repo.remote().heads["main"], repo.remote().tags["v0.2.0"].sha)

    def test_it_makes_no_second_bump_and_opens_no_second_pull_request(
        self, again: Released
    ) -> None:
        assert (bumps(again[0]), len(again[1].asked)) == (1, 1)
