"""The files changed beside a merge main holds, asked of the work tree, against the real git (B-0248).

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, open_git
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str, check: bool = True) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True)
    return done.stdout.strip()


def write(cwd: Path, name: str, text: str = "a change") -> None:
    """Write the file of that name with the text, its parents made."""
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(f"{text}\n", encoding="utf-8")


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A repository on main with README and a branch `work` that adds a.txt and changes README."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    write(path, "README", "first")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "--message", "first")
    git(path, "switch", "--quiet", "--create", "work")
    write(path, "a.txt", "from the branch")
    write(path, "README", "from the branch")
    git(path, "add", "a.txt", "README")
    git(path, "commit", "--quiet", "--message", "work")
    git(path, "switch", "--quiet", "main")
    return path


def hold_merge(path: Path) -> None:
    """Main holds the merge of the branch work, staged and not committed."""
    git(path, "merge", "--no-commit", "--no-ff", "work")


def work_tree(checkout: Path) -> WorkTree:
    """The work tree git finds from the checkout, as the commands open it."""
    opened = open_git(checkout)
    assert opened is not None
    return opened


def test_the_files_the_merge_staged_are_not_listed(checkout: Path) -> None:
    hold_merge(checkout)
    assert work_tree(checkout).uncommitted_beside_merge() == []


def test_a_file_not_tracked_beside_the_merge_is_listed(checkout: Path) -> None:
    hold_merge(checkout)
    write(checkout, "c.txt")
    assert work_tree(checkout).uncommitted_beside_merge() == ["c.txt"]


def test_a_file_a_person_staged_beside_the_merge_is_listed(checkout: Path) -> None:
    hold_merge(checkout)
    write(checkout, "d.txt")
    git(checkout, "add", "d.txt")
    assert work_tree(checkout).uncommitted_beside_merge() == ["d.txt"]


def test_a_file_of_the_merge_changed_after_it_is_listed(checkout: Path) -> None:
    hold_merge(checkout)
    write(checkout, "a.txt", "changed after the merge")
    git(checkout, "add", "a.txt")
    assert work_tree(checkout).uncommitted_beside_merge() == ["a.txt"]


def test_with_no_merge_held_it_answers_as_uncommitted_files(checkout: Path) -> None:
    write(checkout, "README")
    write(checkout, "c.txt")
    opened = work_tree(checkout)
    assert opened.uncommitted_beside_merge() == opened.uncommitted_files() == ["README", "c.txt"]


def test_a_merge_in_conflict_lists_every_changed_file(checkout: Path) -> None:
    write(checkout, "README", "from main")
    git(checkout, "commit", "--quiet", "--all", "--message", "main")
    git(checkout, "merge", "--no-commit", "--no-ff", "work", check=False)
    assert work_tree(checkout).uncommitted_beside_merge() == ["README", "a.txt"]


def test_the_fake_leaves_out_the_files_of_the_merge_it_holds(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    write(repo.checkout, "README", "first")
    base = repo.commit_all(repo.checkout, "first")
    write(repo.checkout, "a.txt", "from the branch")
    repo.heads["work"] = repo.commit_all(repo.checkout, "work")
    repo.heads["main"] = base
    repo.held = (repo.commits[repo.heads["work"]].tree, repo.commits[repo.heads["work"]])
    write(repo.checkout, "c.txt")
    opened = repo.open_git(repo.checkout)
    assert opened is not None
    assert opened.uncommitted_beside_merge() == ["c.txt"]
