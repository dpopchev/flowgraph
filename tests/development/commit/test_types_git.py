"""The Python sources many commits changed, asked of the work tree at once, against the real git.

Each answer is the text of a file before the first commit of those that touched it and after the
last, read in three git commands however many the commits (S-0329).
"""

import os
import subprocess
from pathlib import Path

import pytest

from flowgraph.development.commit import WorkTree, open_git

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
ORDER = "src/shop/order.py"


def git(cwd: Path, *args: str, **env: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, **env},
    )
    return done.stdout.strip()


def commit(cwd: Path, files: dict[str, bytes | None], at: int = 0) -> str:
    """Write each file (delete it for None), commit them, committed `at` seconds in; the sha."""
    for name, content in files.items():
        if content is None:
            git(cwd, "rm", "--quiet", name)
            continue
        (cwd / name).parent.mkdir(parents=True, exist_ok=True)
        (cwd / name).write_bytes(content)
        git(cwd, "add", name)
    when = {"GIT_COMMITTER_DATE": f"2026-01-01T00:00:{at:02d}+00:00"}
    git(cwd, "commit", "--quiet", "--allow-empty", "--message", "work", **when)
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
def checkout(tmp_path: Path) -> Path:
    """A git repository on main holding one commit, a README."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    commit(path, {"README": b"read me\n"})
    return path


def work_tree(checkout: Path) -> WorkTree:
    """The work tree git finds from the checkout, as the commands open it."""
    opened = open_git(checkout)
    assert opened is not None
    return opened


def test_a_file_added_has_no_text_before(checkout: Path) -> None:
    added = commit(checkout, {ORDER: b"class Order: ...\n"})
    assert work_tree(checkout).sources_of([added]) == {ORDER: (None, "class Order: ...\n")}


def test_a_file_changed_has_its_text_before_and_after(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    changed = commit(checkout, {ORDER: b"class Order:\n    id: str\n"})
    assert work_tree(checkout).sources_of([changed]) == {
        ORDER: ("class Order: ...\n", "class Order:\n    id: str\n")
    }


def test_a_file_deleted_has_no_text_after(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"})
    deleted = commit(checkout, {ORDER: None})
    assert work_tree(checkout).sources_of([deleted]) == {ORDER: ("class Order: ...\n", None)}


def test_two_commits_on_one_file_give_the_text_before_the_first_and_after_the_last(
    checkout: Path,
) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"}, at=1)
    first = commit(checkout, {ORDER: b"class Order:\n    id: str\n"}, at=2)
    last = commit(checkout, {ORDER: b"class Order:\n    id: int\n"}, at=3)
    assert work_tree(checkout).sources_of([last, first]) == {
        ORDER: ("class Order: ...\n", "class Order:\n    id: int\n")
    }


def test_a_file_changed_and_changed_back_is_not_answered(checkout: Path) -> None:
    commit(checkout, {ORDER: b"class Order: ...\n"}, at=1)
    first = commit(checkout, {ORDER: b"class Order:\n    id: str\n"}, at=2)
    last = commit(checkout, {ORDER: b"class Order: ...\n"}, at=3)
    assert work_tree(checkout).sources_of([first, last]) == {}


def test_a_file_that_is_no_python_or_not_below_src_is_not_answered(checkout: Path) -> None:
    other = commit(checkout, {"src/notes.txt": b"a\n", "tools/run.py": b"x = 1\n"})
    assert work_tree(checkout).sources_of([other]) == {}


def test_a_merge_is_read_against_its_first_parent(checkout: Path) -> None:
    git(checkout, "switch", "--quiet", "--create", "wi/work")
    commit(checkout, {ORDER: b"class Order: ...\n"}, at=1)
    git(checkout, "switch", "--quiet", "main")
    commit(checkout, {"README": b"changed\n"}, at=2)
    git(checkout, "merge", "--quiet", "--no-ff", "--message", "merge", "wi/work")
    merged = git(checkout, "rev-parse", "HEAD")
    assert work_tree(checkout).sources_of([merged]) == {ORDER: (None, "class Order: ...\n")}


def test_a_sha_git_does_not_know_is_left_out(checkout: Path) -> None:
    added = commit(checkout, {ORDER: b"class Order: ...\n"})
    assert work_tree(checkout).sources_of(["f" * 40, added, ""]) == {
        ORDER: (None, "class Order: ...\n")
    }


def test_a_file_that_is_not_utf_8_is_read_with_its_bytes_replaced(checkout: Path) -> None:
    added = commit(checkout, {ORDER: b"x = '\xff'\n"})
    assert work_tree(checkout).sources_of([added]) == {ORDER: (None, "x = '�'\n")}


def commands_for(checkout: Path, count: int, monkeypatch: pytest.MonkeyPatch) -> int:
    """The git commands one read of the sources of `count` commits runs."""
    shas = [commit(checkout, {ORDER: f"x = {each}\n".encode()}, at=each) for each in range(count)]
    tree = work_tree(checkout)
    run, started = subprocess.run, []

    def counted(command: list[str], *args: object, **kwargs: object) -> object:
        started.append(command)
        return run(command, *args, **kwargs)  # type: ignore[call-overload]

    monkeypatch.setattr(subprocess, "run", counted)
    tree.sources_of(shas)
    return len(started)


def test_the_read_of_one_commit_runs_three_git_commands(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_for(checkout, 1, monkeypatch) == 3


def test_the_read_of_five_commits_runs_the_same_three_git_commands(
    checkout: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert commands_for(checkout, 5, monkeypatch) == 3
