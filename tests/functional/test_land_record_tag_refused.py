"""B-0220: a tag a landing makes after the carry of its record and git refuses is one of a landed
work item: its lines stay, the refusal ends the error output, and the status is 2.

A push of the tag refused ends with the git push that brings it (B-0221#2); a tag refused names
fgraph release, with --approved where a release is held (S-0339). Neither says the work item is
not completed or lands it again. Run on the fakes of git and of the tracker; no socket is opened,
no token is read and no release is run.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.development.git_command import GitError
from flowgraph.development.tag_git import TagPushError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_record_setup import merging, takes_pull_requests
from tests.functional.test_land_record_open import unmerged_record
from tests.tracker.landing import LAND
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional

TAGGED = '[delivery]\npush = true\nmain = "pull-request"\ntag = "close"\n'
INSTALL = 'install = "make install"\n'
DEVELOPER = 'approver = "developer"\n'
BY_HAND = "git push origin refs/tags/v0.1.0:refs/tags/v0.1.0"
RELEASE = "run fgraph release --version v0.1.0"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def push_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first push of a tag is refused by the remote, as a TagPushError names its remote."""
    taken = FakeGit.push_tag
    refused: list[str] = []

    def push_tag(self: FakeGit, branch: str, tag: str) -> str:
        if refused:
            return taken(self, branch, tag)
        refused.append(tag)
        raise TagPushError(f"git push origin {tag} failed: the remote refused it", "origin")

    monkeypatch.setattr(FakeGit, "push_tag", push_tag)


@pytest.fixture
def tag_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Git refuses to make the tag."""

    def make_tag(self: FakeGit, tag: str, message: str, branch: str) -> str:
        raise GitError(f"git tag {tag} failed: refused")

    monkeypatch.setattr(FakeGit, "make_tag", make_tag)


def landed(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker, delivery: str = TAGGED, install: int = 0
) -> Outcome:
    """Land S-0001 on the fakes with the delivery table, its install ending with that status."""
    checkout = takes_pull_requests(tmp_path, repo, tracker, delivery)
    return fgraph_on_fake(
        LAND,
        checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
        run_gate=lambda command, directory: install if command == "make install" else 0,
    )


class TestPushRefused:
    @pytest.fixture
    def outcome(self, tmp_path: Path, repo: FakeGit, push_refused: None) -> Outcome:
        return landed(tmp_path, repo, merging(repo))

    def test_the_status_is_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_the_line_of_the_tag_made_ends_the_output(
        self, outcome: Outcome, repo: FakeGit
    ) -> None:
        assert outcome.out.endswith(f"tagged v0.1.0 at {repo.tags['v0.1.0'].sha[:7]}\n")

    def test_the_refusal_ends_the_error_output_with_the_git_push(self, outcome: Outcome) -> None:
        assert outcome.err.splitlines()[-1].endswith(f"it is not pushed -- run {BY_HAND}")

    def test_it_does_not_say_the_work_item_is_not_completed(self, outcome: Outcome) -> None:
        assert "not completed" not in outcome.err

    def test_the_printed_git_push_brings_the_tag_to_the_remote_main(
        self, outcome: Outcome, repo: FakeGit
    ) -> None:
        printed = outcome.err.splitlines()[-1].rpartition("run git push ")[2]
        tag = printed.partition(":")[2].removeprefix("refs/tags/")
        repo.push_tag("main", tag)
        assert repo.remote().tags["v0.1.0"].sha == repo.remote().heads["main"]


class TestTagRefused:
    @pytest.fixture
    def outcome(self, tmp_path: Path, repo: FakeGit, tag_refused: None) -> Outcome:
        return landed(tmp_path, repo, merging(repo))

    def test_the_status_is_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_the_refusal_ends_the_error_output_with_fgraph_release(self, outcome: Outcome) -> None:
        refused = "git tag v0.1.0 failed: refused -- main is not tagged v0.1.0"
        assert outcome.err.splitlines()[-1] == f"fgraph: error: {refused} -- {RELEASE}"

    def test_it_does_not_say_the_work_item_is_not_completed(self, outcome: Outcome) -> None:
        assert "not completed" not in outcome.err


def test_under_the_developer_the_refused_tag_names_fgraph_release_with_approved(
    tmp_path: Path, repo: FakeGit, tag_refused: None
) -> None:
    outcome = landed(tmp_path, repo, merging(repo), TAGGED + DEVELOPER)
    assert outcome.err.splitlines()[-1].endswith(f"-- {RELEASE} --approved")


class TestInstallFailsBesideARecordLeftOpen:
    @pytest.fixture
    def outcome(self, tmp_path: Path, repo: FakeGit) -> Outcome:
        return landed(tmp_path, repo, unmerged_record(repo), TAGGED + INSTALL, install=1)

    def test_the_status_is_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_the_output_ends_with_the_line_that_names_fgraph_release(
        self, outcome: Outcome
    ) -> None:
        assert outcome.out.splitlines()[-1].endswith(f"remote lacks -- {RELEASE}")

    def test_the_error_output_says_the_install_failed(self, outcome: Outcome) -> None:
        assert "the landing stands" in outcome.err
