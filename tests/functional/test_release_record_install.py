"""The note of the install of a release on a main that takes pull requests alone: committed on
main as before, not pushed, and left there for the next record-pull-request.

Run on the fake of the port of git and the fake tracker, as test_release_record_pull.py is.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_record_pull import (
    BUMP,
    KEY,
    merging,
    release,
    taking_pull_requests,
)

pytestmark = pytest.mark.functional

INSTALL = 'install = "true"\n'
NOTE = "the note of the install of v0.2.0 waits on main for fgraph record push\n"

# The repository and what fgraph said.
Installed = tuple[FakeGit, Outcome]


def installed(tmp_path: Path, delivery: str) -> Installed:
    """A release with --yes of a record whose delivery is that table, its install passing."""
    repo = taking_pull_requests(tmp_path, delivery)
    return repo, release(repo, merging(repo), "--yes")


def noted(repo: FakeGit) -> bool:
    """Whether the head of main is the commit of the note of the install of v0.2.0."""
    return repo.at("main").message.startswith("fgraph: note the install of v0.2.0")


class TestUnderTheKey:
    @pytest.fixture
    def done(self, tmp_path: Path) -> Installed:
        return installed(tmp_path, f"{KEY}{INSTALL}")

    def test_it_exits_with_zero(self, done: Installed) -> None:
        assert done[1].status == 0

    def test_the_note_is_committed_on_main(self, done: Installed) -> None:
        assert noted(done[0])

    def test_main_is_not_pushed(self, done: Installed) -> None:
        assert ("main", "main") not in done[0].pushes

    def test_the_remote_main_lacks_the_note(self, done: Installed) -> None:
        repo = done[0]
        assert repo.remote().heads["main"] != repo.heads["main"]

    def test_it_ends_with_the_note_that_waits(self, done: Installed) -> None:
        assert done[1].out.endswith(f"installed: true passed\n{NOTE}")


class TestWithTheKeyLeftOut:
    @pytest.fixture
    def done(self, tmp_path: Path) -> Installed:
        repo = taking_pull_requests(
            tmp_path, f'[delivery]\npush = true\nbump = "{BUMP}"\n{INSTALL}'
        )
        repo.refused_pushes.clear()
        return repo, release(repo, merging(repo), "--yes")

    def test_the_note_is_committed_on_main(self, done: Installed) -> None:
        assert noted(done[0])

    def test_main_is_pushed_with_the_note(self, done: Installed) -> None:
        repo = done[0]
        assert repo.remote().heads["main"] == repo.heads["main"]

    def test_it_says_nothing_of_a_note_that_waits(self, done: Installed) -> None:
        assert NOTE not in done[1].out
