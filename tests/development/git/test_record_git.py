"""The git steps of a record-pull-request, against the real git and a bare origin.

The identity of every commit comes from the environment and no git config is read.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import open_git
from flowgraph.development.git import GitError
from flowgraph.development.pull_git import catch_up
from flowgraph.development.record_git import ahead, push_to
from flowgraph.development.steps import CommitAhead

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
TARGET = "fgraph/record"


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str, content: str = "") -> str:
    """Commit a file of that name in cwd; the whole sha."""
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(content or f"{name}\n", encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", f"write {name}")
    return git(cwd, "rev-parse", "HEAD")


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
def origin(tmp_path: Path) -> Path:
    """A bare repository on main."""
    path = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(path))
    return path


@pytest.fixture
def tracking(tmp_path: Path, origin: Path) -> Path:
    """A repository on main with one commit, pushed to the origin and tracking it."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, "README")
    git(path, "remote", "add", "origin", str(origin))
    git(path, "push", "--quiet", "--set-upstream", "origin", "main")
    return path


def other_clone(tmp_path: Path, origin: Path) -> Path:
    """A clone of the origin of its own, as another developer holds."""
    other = tmp_path / "other"
    git(tmp_path, "clone", "--quiet", str(origin), str(other))
    return other


def test_a_main_its_remote_holds_whole_has_no_commit_ahead(tracking: Path) -> None:
    assert ahead(tracking, "main") == []


def test_the_commits_ahead_are_newest_first_with_sha_subject_and_files(tracking: Path) -> None:
    first = commit(tracking, ".fgraph/items/S-0001.toml")
    second = commit(tracking, ".fgraph/items/S-0002.toml")
    assert ahead(tracking, "main") == [
        CommitAhead(second, "write .fgraph/items/S-0002.toml", (".fgraph/items/S-0002.toml",)),
        CommitAhead(first, "write .fgraph/items/S-0001.toml", (".fgraph/items/S-0001.toml",)),
    ]


def test_the_commits_ahead_are_read_after_a_fetch_of_the_remote_main(
    tracking: Path, origin: Path, tmp_path: Path
) -> None:
    mine = commit(tracking, ".fgraph/items/S-0001.toml")
    other = other_clone(tmp_path, origin)
    git(other, "fetch", "--quiet", str(tracking), "main")
    git(other, "merge", "--quiet", "--ff-only", "FETCH_HEAD")
    git(other, "push", "--quiet", "origin", "main")
    assert (mine, ahead(tracking, "main")) == (git(origin, "rev-parse", "main"), [])


def test_a_merge_made_by_the_catch_up_lists_no_file_of_its_own(
    tracking: Path, origin: Path, tmp_path: Path
) -> None:
    other = other_clone(tmp_path, origin)
    commit(other, "src/theirs.py")
    git(other, "push", "--quiet", "origin", "main")
    commit(tracking, ".fgraph/items/S-0001.toml")
    catch_up(tracking, "main")
    assert [held.files for held in ahead(tracking, "main")] == [(), (".fgraph/items/S-0001.toml",)]


def test_a_main_that_tracks_no_branch_raises_naming_it(tmp_path: Path) -> None:
    path = tmp_path / "alone"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, "README")
    with pytest.raises(GitError, match=r"^main tracks no branch of a remote to push to$"):
        ahead(path, "main")


def test_a_push_to_puts_main_on_the_named_branch_of_the_origin(
    tracking: Path, origin: Path
) -> None:
    commit(tracking, ".fgraph/items/S-0001.toml")
    push_to(tracking, "main", TARGET)
    assert git(origin, "rev-parse", TARGET) == git(tracking, "rev-parse", "main")


def test_a_push_to_answers_the_name_of_the_remote(tracking: Path) -> None:
    assert push_to(tracking, "main", TARGET) == "origin"


def test_a_push_to_leaves_main_of_the_origin_where_it_was(tracking: Path, origin: Path) -> None:
    before = git(origin, "rev-parse", "main")
    commit(tracking, ".fgraph/items/S-0001.toml")
    push_to(tracking, "main", TARGET)
    assert git(origin, "rev-parse", "main") == before


def test_a_push_to_makes_no_local_branch_and_sets_no_upstream(tracking: Path) -> None:
    push_to(tracking, "main", TARGET)
    branches = git(tracking, "for-each-ref", "--format=%(refname) %(upstream)", "refs/heads")
    assert branches == "refs/heads/main refs/remotes/origin/main"


def test_a_push_to_that_is_no_fast_forward_raises_naming_the_command(
    tracking: Path, origin: Path, tmp_path: Path
) -> None:
    other = other_clone(tmp_path, origin)
    commit(other, "elsewhere.txt")
    git(other, "push", "--quiet", "origin", f"main:{TARGET}")
    with pytest.raises(
        GitError, match=rf"^git push --quiet origin refs/heads/main:refs/heads/{TARGET} failed: "
    ):
        push_to(tracking, "main", TARGET)


def test_a_push_to_a_removed_origin_raises_naming_the_command(tracking: Path, origin: Path) -> None:
    shutil.rmtree(origin)
    with pytest.raises(GitError, match=r"^git push "):
        push_to(tracking, "main", TARGET)


def test_the_work_tree_of_open_git_lists_the_commits_ahead_through_ahead(tracking: Path) -> None:
    sha = commit(tracking, ".fgraph/items/S-0001.toml")
    work_tree = open_git(tracking)
    listed = None if work_tree is None else work_tree.landing.ahead("main")
    assert listed == [
        CommitAhead(sha, "write .fgraph/items/S-0001.toml", (".fgraph/items/S-0001.toml",))
    ]


def test_the_work_tree_of_open_git_pushes_through_push_to(tracking: Path, origin: Path) -> None:
    work_tree = open_git(tracking)
    pushed = None if work_tree is None else work_tree.landing.push_to("main", TARGET)
    assert (pushed, git(origin, "rev-parse", TARGET)) == (
        "origin",
        git(tracking, "rev-parse", "main"),
    )
