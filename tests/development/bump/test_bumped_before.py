"""The bump commit an earlier release made, told from any other commit, on the fake of git.

The command of the bump is run by a runner of the test, which writes VERSION in the folder it
is given as the command line asks; no shell is started.
"""

from pathlib import Path

import pytest

from flowgraph.development.bump import bump_message, bumped_before
from flowgraph.development.commit import WorkTree
from flowgraph.development.steps import CommitAhead
from flowgraph.record import NOT_BUMPED, BumpedBy
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.command

BUMP = BumpedBy("write {version}")
SUBJECT = bump_message("v0.2.0")


class Runner:
    """The runner of the bump: writes the version of `write X.Y.Z` to VERSION in the folder; the
    status it is given, and each folder it ran in noted."""

    def __init__(self, status: int = 0) -> None:
        self.status = status
        self.folders: list[Path] = []

    def __call__(self, line: str, folder: Path) -> int:
        self.folders.append(folder)
        (folder / "VERSION").write_text(f"{line.removeprefix('write ')}\n", encoding="utf-8")
        return self.status


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository on main whose first commit holds VERSION 0.1.0 and app.py."""
    made = FakeGit(tmp_path / "project")
    (made.checkout / "VERSION").write_text("0.1.0\n", encoding="utf-8")
    (made.checkout / "app.py").write_text("a\n", encoding="utf-8")
    made.commit_all(made.checkout, "feat: start")
    return made


def committed(repo: FakeGit, subject: str, files: dict[str, str]) -> CommitAhead:
    """Commit those files with that content on main under the subject; the commit as ahead."""
    for name, content in files.items():
        (repo.checkout / name).write_text(content, encoding="utf-8")
    sha = repo.commit_all(repo.checkout, subject, *files)
    return CommitAhead(sha, subject, tuple(files))


def tree(repo: FakeGit) -> WorkTree:
    """The work tree of the checkout."""
    opened = repo.open_git(repo.checkout)
    assert opened is not None
    return opened


def test_the_bump_of_the_version_is_returned(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    assert bumped_before([bump], "v0.2.0", BUMP, tree(repo), Runner()) == {bump.sha}


def test_a_commit_with_another_subject_is_not_returned(repo: FakeGit) -> None:
    other = committed(repo, "chore: write the version", {"VERSION": "0.2.0\n"})
    assert bumped_before([other], "v0.2.0", BUMP, tree(repo), Runner()) == frozenset()


def test_a_commit_that_changes_one_more_file_is_not_returned(repo: FakeGit) -> None:
    lookalike = committed(repo, SUBJECT, {"VERSION": "0.2.0\n", "app.py": "b\n"})
    assert bumped_before([lookalike], "v0.2.0", BUMP, tree(repo), Runner()) == frozenset()


def test_a_bump_of_another_version_is_not_returned(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    assert bumped_before([bump], "v0.3.0", BUMP, tree(repo), Runner()) == frozenset()


def test_a_commit_whose_command_fails_there_is_not_returned(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    assert bumped_before([bump], "v0.2.0", BUMP, tree(repo), Runner(status=3)) == frozenset()


def test_the_command_runs_in_a_worktree_of_the_first_parent(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    runner = Runner()
    bumped_before([bump], "v0.2.0", BUMP, tree(repo), runner)
    assert runner.folders[0] != repo.checkout


def test_the_worktree_is_removed_when_the_command_fails(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    runner = Runner(status=3)
    bumped_before([bump], "v0.2.0", BUMP, tree(repo), runner)
    assert not runner.folders[0].exists()


def test_the_worktree_is_removed_when_the_command_passes(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    runner = Runner()
    bumped_before([bump], "v0.2.0", BUMP, tree(repo), runner)
    assert not runner.folders[0].exists()


def test_no_bump_returns_nothing_and_runs_nothing(repo: FakeGit) -> None:
    bump = committed(repo, SUBJECT, {"VERSION": "0.2.0\n"})
    runner = Runner()
    bumped_before([bump], "v0.2.0", NOT_BUMPED, tree(repo), runner)
    assert runner.folders == []
