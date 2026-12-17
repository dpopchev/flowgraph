"""A file whose name holds an accent, read from the output of the real git as the disk spells it.

Git quotes such a name in octal in a listing it does not end with a NUL (B-0223); run_git asks it
not to, so the name a command prints or hands back to git is the file's own. The identity of every
commit comes from the environment and no git config is read.
"""

from pathlib import Path

import pytest

from flowgraph.development.before_git import checked_out_with_tests
from flowgraph.development.git import MergeConflictError, merge_uncommitted
from flowgraph.development.git_command import run_git
from flowgraph.development.sync_git import behind_main, merge_branch, uncommitted

pytestmark = pytest.mark.edge

NAME = "café.txt"


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "a developer")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "developer@example.com")
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def commit(path: Path, name: str, text: str) -> None:
    """Write the file and commit it."""
    (path / name).parent.mkdir(parents=True, exist_ok=True)
    (path / name).write_text(text, encoding="utf-8")
    run_git(path, "add", "--all")
    run_git(path, "commit", "--quiet", "--message", f"change {name}")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """A repository on main with one commit of a file with an accent, on wi/S-0001 beside it."""
    path = tmp_path / "project"
    path.mkdir()
    run_git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, NAME, "base\n")
    return path


def conflicted(path: Path) -> None:
    """Leave the repository on wi/S-0001 with main and the branch each changed the file."""
    run_git(path, "checkout", "--quiet", "-b", "wi/S-0001")
    commit(path, NAME, "branch\n")
    run_git(path, "checkout", "--quiet", "main")
    commit(path, NAME, "main\n")
    run_git(path, "checkout", "--quiet", "wi/S-0001")


def test_a_conflict_on_the_name_answers_it_as_the_disk_spells_it(repository: Path) -> None:
    conflicted(repository)
    assert merge_branch(repository, "main", "merge main") == [NAME]


def test_a_change_not_committed_to_the_name_is_answered_as_the_disk_spells_it(
    repository: Path,
) -> None:
    (repository / NAME).write_text("changed\n", encoding="utf-8")
    assert uncommitted(repository) == [NAME]


def test_a_landing_that_conflicts_on_the_name_names_it_and_leaves_no_merge(
    repository: Path,
) -> None:
    conflicted(repository)
    with pytest.raises(MergeConflictError, match=f"conflict in {NAME} "):
        merge_uncommitted(repository, "main")
    assert not (repository / ".git" / "MERGE_HEAD").exists()


def test_a_file_main_changed_under_the_directory_inside_is_not_outside_it(
    repository: Path,
) -> None:
    run_git(repository, "checkout", "--quiet", "-b", "wi/S-0001")
    commit(repository, "other.txt", "branch\n")
    run_git(repository, "checkout", "--quiet", "main")
    commit(repository, "résumé/record.toml", "main\n")
    assert behind_main(repository, "wi/S-0001", Path("résumé")) == []


def test_a_test_file_with_an_accent_is_taken_from_the_commit_into_the_checkout_before(
    repository: Path,
) -> None:
    commit(repository, "tests/tést.py", "x\n")
    sha = run_git(repository, "rev-parse", "HEAD")
    with checked_out_with_tests(repository, "HEAD~1", sha, ["tests/"]) as before:
        assert (before / "tests" / "tést.py").read_text(encoding="utf-8") == "x\n"
