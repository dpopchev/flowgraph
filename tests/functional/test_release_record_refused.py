"""The refusals of S-0336: a release on a main that takes pull requests alone, which no
record-pull-request can carry, is refused before anything is bumped, tagged or pushed.

Run on the fake of the port of git and the fake tracker, as test_release_record_pull.py is.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_record_pull import (
    BUMP,
    KEY,
    SUBJECT,
    merging,
    release,
    taking_pull_requests,
)
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

DEVELOPMENT = "[development]\nenabled = true\n"
NO_PUSH = f'[delivery]\npush = false\nmain = "pull-request"\nbump = "{BUMP}"\n'

# The repository, the tracker and what fgraph said.
Refused = tuple[FakeGit, FakeTracker, Outcome]


def configured(repo: FakeGit, text: str) -> None:
    """Write the configuration of the record and commit it on main, a commit of the record."""
    (repo.checkout / ".fgraph" / "config.toml").write_text(text, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: configure the record", ".fgraph/config.toml")


def bumped(repo: FakeGit) -> bool:
    """Whether main holds a commit whose subject is that of the bump to 0.2.0."""
    return any(subject.startswith(SUBJECT) for _, subject in repo.subjects("main"))


def refused_by(tmp_path: Path, text: str) -> Refused:
    """A release with --yes of the record configured with that text."""
    repo = taking_pull_requests(tmp_path)
    configured(repo, text)
    tracker = merging(repo)
    return repo, tracker, release(repo, tracker, "--yes")


class TestACommitOutsideTheRecord:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        repo = taking_pull_requests(tmp_path)
        (repo.checkout / "notes.txt").write_text("a note\n", encoding="utf-8")
        repo.commit_all(repo.checkout, "docs: write a note", "notes.txt")
        tracker = merging(repo)
        return repo, tracker, release(repo, tracker, "--yes")

    def test_it_is_refused_with_exit_2(self, refused: Refused) -> None:
        assert refused[2].status == 2

    def test_it_names_the_commit_after_the_tag_not_made(self, refused: Refused) -> None:
        assert (
            "v0.2.0 is not tagged, nothing is bumped: fgraph record push carries the commits"
            " of the record alone:"
        ) in refused[2].err

    def test_it_names_the_files_of_the_commit(self, refused: Refused) -> None:
        assert "docs: write a note changes notes.txt" in refused[2].err

    def test_nothing_is_bumped(self, refused: Refused) -> None:
        assert not bumped(refused[0])

    def test_nothing_is_tagged(self, refused: Refused) -> None:
        assert "v0.2.0" not in refused[0].tags

    def test_no_pull_request_is_opened(self, refused: Refused) -> None:
        assert refused[1].asked == []

    def test_nothing_is_pushed(self, refused: Refused) -> None:
        assert refused[0].pushes == []


def test_a_commit_with_the_subject_of_the_bump_that_changes_one_more_file_is_refused(
    tmp_path: Path,
) -> None:
    repo = taking_pull_requests(tmp_path)
    (repo.checkout / "VERSION").write_text("0.2.0\n", encoding="utf-8")
    (repo.checkout / "app.py").write_text("print()\n", encoding="utf-8")
    repo.commit_all(repo.checkout, SUBJECT, "VERSION", "app.py")
    assert "changes VERSION, app.py" in release(repo, merging(repo), "--yes").err


class TestNoTracker:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return refused_by(tmp_path, f"{DEVELOPMENT}{KEY}")

    def test_it_is_refused_with_exit_2(self, refused: Refused) -> None:
        assert refused[2].status == 2

    def test_it_names_tracker_name(self, refused: Refused) -> None:
        assert (
            'v0.2.0 is not tagged: delivery.main = "pull-request" carries the record by a'
            " record-pull-request in the tracker, and no tracker is set -- set tracker.name"
            " with fgraph config set"
        ) in refused[2].err

    def test_nothing_is_bumped(self, refused: Refused) -> None:
        assert not bumped(refused[0])


class TestABumpWithThePushOff:
    @pytest.fixture
    def refused(self, tmp_path: Path) -> Refused:
        return refused_by(tmp_path, f"{DEVELOPMENT}{NO_PUSH}{MAPPING}{token_line(tmp_path)}")

    def test_it_is_refused_with_exit_2(self, refused: Refused) -> None:
        assert refused[2].status == 2

    def test_it_names_delivery_push(self, refused: Refused) -> None:
        assert (
            'v0.2.0 is not tagged: delivery.main = "pull-request" carries a bump commit by a'
            " record-pull-request alone, and delivery.push is false -- run fgraph config set"
            " delivery.push true"
        ) in refused[2].err

    def test_nothing_is_bumped(self, refused: Refused) -> None:
        assert not bumped(refused[0])

    def test_nothing_is_tagged(self, refused: Refused) -> None:
        assert "v0.2.0" not in refused[0].tags


class TestTheApproverDeveloper:
    @pytest.fixture
    def warned(self, tmp_path: Path) -> Refused:
        approver = f'{DEVELOPMENT}approver = "developer"\n'
        return refused_by(tmp_path, f"{approver}{KEY}{MAPPING}{token_line(tmp_path)}")

    def test_it_exits_with_zero(self, warned: Refused) -> None:
        assert warned[2].status == 0

    def test_it_prints_one_warning_line(self, warned: Refused) -> None:
        assert warned[2].err == (
            '[WARN] not implemented yet: a release under delivery.main = "pull-request" and'
            " development.approver = developer -- nothing is bumped or tagged\n"
        )

    def test_nothing_is_bumped(self, warned: Refused) -> None:
        assert not bumped(warned[0])

    def test_no_pull_request_is_opened_or_approved(self, warned: Refused) -> None:
        assert (warned[1].asked, warned[1].calls) == ([], [])

    def test_nothing_is_tagged(self, warned: Refused) -> None:
        assert "v0.2.0" not in warned[0].tags


def test_a_plain_release_prints_its_plan_as_before(tmp_path: Path) -> None:
    repo = taking_pull_requests(tmp_path)
    (repo.checkout / "notes.txt").write_text("a note\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "docs: write a note", "notes.txt")
    assert release(repo, merging(repo)).out == (
        "next v0.2.0 (minor: S-0001 is a Story); tag with --yes, --patch, --minor or --version\n"
    )
