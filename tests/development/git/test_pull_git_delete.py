"""The git adapters that read a branch on the remote and delete it there, against the real git and a
local bare origin.

The identity of every commit comes from the environment and no git config is read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import open_git
from flowgraph.development.git import GitError
from flowgraph.development.pull_git import delete_remote, push_beside, remote_tip

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
BRANCH = "wi/S-0001-a-slug"


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str) -> None:
    """Commit a file of that name in cwd."""
    (cwd / name).write_text(f"{name}\n", encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", f"write {name}")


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
def published(tmp_path: Path, origin: Path) -> Path:
    """The checkout whose main tracks the origin, the branch of a work item pushed there, then
    deleted locally as a landing does, back on main."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, "README")
    git(path, "remote", "add", "origin", str(origin))
    git(path, "push", "--quiet", "--set-upstream", "origin", "main")
    git(path, "switch", "--quiet", "--create", BRANCH)
    commit(path, "work.txt")
    git(path, "switch", "--quiet", "main")
    push_beside(path, BRANCH, "main")
    git(path, "branch", "--quiet", "--delete", "--force", BRANCH)
    return path


def tip_on(origin: Path) -> str:
    """The sha of the branch on the origin."""
    return git(origin, "rev-parse", BRANCH)


def moved_on(tmp_path: Path, origin: Path) -> str:
    """A commit pushed to the branch on the origin from a clone of its own; its sha."""
    other = tmp_path / "other"
    git(tmp_path, "clone", "--quiet", "--branch", BRANCH, str(origin), str(other))
    commit(other, "late.txt")
    git(other, "push", "--quiet", "origin", BRANCH)
    return git(other, "rev-parse", "HEAD")


def test_the_tip_is_the_full_sha_the_branch_is_at_on_the_origin(
    published: Path, origin: Path
) -> None:
    assert remote_tip(published, BRANCH, "main") == tip_on(origin)


def test_the_tip_of_a_branch_the_origin_lacks_is_none(published: Path) -> None:
    assert remote_tip(published, "wi/S-0002-other", "main") is None


def test_the_tip_of_a_main_that_tracks_no_branch_raises_naming_it(tmp_path: Path) -> None:
    alone = tmp_path / "alone"
    alone.mkdir()
    git(alone, "init", "--quiet", "--initial-branch", "main")
    with pytest.raises(GitError, match=r"^main tracks no branch of a remote to push to$"):
        remote_tip(alone, BRANCH, "main")


def test_the_tip_of_a_removed_origin_raises_naming_the_command(
    published: Path, origin: Path
) -> None:
    origin.rename(origin.with_name("moved.git"))
    with pytest.raises(GitError, match=r"^git ls-remote "):
        remote_tip(published, BRANCH, "main")


def test_a_deletion_at_the_commit_read_names_the_remote(published: Path, origin: Path) -> None:
    assert delete_remote(published, BRANCH, "main", tip_on(origin)) == "origin"


def test_a_deletion_at_the_commit_read_leaves_the_branch_gone_from_the_origin(
    published: Path, origin: Path
) -> None:
    delete_remote(published, BRANCH, "main", tip_on(origin))
    assert remote_tip(published, BRANCH, "main") is None


def test_a_deletion_leaves_main_of_the_origin_where_it_was(published: Path, origin: Path) -> None:
    before = git(origin, "rev-parse", "main")
    delete_remote(published, BRANCH, "main", tip_on(origin))
    assert git(origin, "rev-parse", "main") == before


def test_a_deletion_of_a_branch_moved_since_the_read_is_refused_as_stale(
    published: Path, origin: Path, tmp_path: Path
) -> None:
    read = tip_on(origin)
    moved_on(tmp_path, origin)
    with pytest.raises(GitError, match=r"(?s)^git push .*stale info"):
        delete_remote(published, BRANCH, "main", read)


def test_a_deletion_of_a_branch_moved_since_the_read_leaves_it_with_its_new_commit(
    published: Path, origin: Path, tmp_path: Path
) -> None:
    read = tip_on(origin)
    late = moved_on(tmp_path, origin)
    with pytest.raises(GitError):
        delete_remote(published, BRANCH, "main", read)
    assert tip_on(origin) == late


def test_a_deletion_the_hook_of_the_origin_refuses_leaves_the_branch(
    published: Path, origin: Path
) -> None:
    hook = origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\necho refused by policy >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    read = tip_on(origin)
    with pytest.raises(GitError, match=r"(?s)^git push .*refused by policy"):
        delete_remote(published, BRANCH, "main", read)
    assert tip_on(origin) == read


def test_a_deletion_beside_a_main_that_tracks_no_branch_raises_naming_it(tmp_path: Path) -> None:
    alone = tmp_path / "alone"
    alone.mkdir()
    git(alone, "init", "--quiet", "--initial-branch", "main")
    with pytest.raises(GitError, match=r"^main tracks no branch of a remote to push to$"):
        delete_remote(alone, BRANCH, "main", "0" * 40)


def test_a_deletion_sets_no_upstream_and_changes_no_config(published: Path, origin: Path) -> None:
    before = git(published, "config", "--local", "--list")
    delete_remote(published, BRANCH, "main", tip_on(origin))
    assert git(published, "config", "--local", "--list") == before


def test_a_deletion_changes_no_local_branch(published: Path, origin: Path) -> None:
    before = git(published, "for-each-ref", "refs/heads")
    delete_remote(published, BRANCH, "main", tip_on(origin))
    assert git(published, "for-each-ref", "refs/heads") == before


def test_the_work_tree_of_open_git_reads_the_tip_through_the_adapter(
    published: Path, origin: Path
) -> None:
    work_tree = open_git(published)
    read = None if work_tree is None else work_tree.landing.remote_tip(BRANCH, "main")
    assert read == tip_on(origin)


def test_the_work_tree_of_open_git_deletes_through_the_adapter(
    published: Path, origin: Path
) -> None:
    work_tree = open_git(published)
    if work_tree is not None:
        work_tree.landing.delete_remote(BRANCH, "main", tip_on(origin))
    assert remote_tip(published, BRANCH, "main") is None
