"""The criterion of S-0268: fgraph shortfall names the path git says a gone governed path moved to.

Run end to end through `run` on a real git repository in a temporary directory, never a faked git;
the identity of every commit comes from the environment and no git config is read.
"""

import json
import subprocess
from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
STORY = ["add", "story", "the story", *CRITERION, "--about", "gate"]
GONE = "src/gone.py"
MID = "src/mid.py"
NEW = "src/new.py"
HEADINGS = "item-about-no-term (0)\nterm-nothing-is-about (0)\nstanding-line-no-file-no-term (0)\n"
UNMOVED = (
    f"{HEADINGS}standing-line-path-gone (1)\n  S-0001#1  {GONE}\ndoc-no-standing-line (0)\n"
    "term-no-module (0)\npackage-no-term (0)\n"
    "nothing was read under src/: term-no-module and package-no-term list nothing\n"
)
MOVED = (
    f"{HEADINGS}standing-line-path-gone (1)\n  S-0001#1  {GONE}  moved to {NEW}\n"
    "doc-no-standing-line (0)\nterm-no-module (0)\npackage-no-term (0)\n"
)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def git(cwd: Path, *args: str) -> None:
    """Run the git command in cwd; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def commit(cwd: Path, message: str) -> None:
    """Stage every change of cwd and commit it under the message."""
    git(cwd, "add", "--all")
    git(cwd, "commit", "--quiet", "--message", message)


def repository(cwd: Path) -> Path:
    """A git repository holding the file GONE, committed, and a record with the line on it."""
    git(cwd, "init", "--quiet", "--initial-branch", "main")
    (cwd / GONE).parent.mkdir(parents=True)
    (cwd / GONE).write_text("x\n", encoding="utf-8")
    commit(cwd, "add gone")
    fgraph(TERM, cwd)
    fgraph(STORY, cwd)
    fgraph(
        [
            "note",
            "S-0001",
            "--decision",
            "a rule",
            "--mark",
            "standing",
            "--about",
            "gate",
            "--governs",
            GONE,
        ],
        cwd,
    )
    return cwd


def move(cwd: Path, old: str, new: str) -> None:
    """Rename the file old to new in git and commit the rename."""
    (cwd / new).parent.mkdir(parents=True, exist_ok=True)
    git(cwd, "mv", old, new)
    commit(cwd, f"move {old} to {new}")


def test_a_gone_path_git_moved_is_listed_beside_the_path_it_moved_to(tmp_path: Path) -> None:
    repo = repository(tmp_path)
    move(repo, GONE, NEW)
    assert fgraph(["shortfall"], repo).out == MOVED


def test_a_chain_of_moves_names_the_path_it_ended_at(tmp_path: Path) -> None:
    repo = repository(tmp_path)
    move(repo, GONE, MID)
    move(repo, MID, NEW)
    assert fgraph(["shortfall"], repo).out == MOVED


def test_a_move_to_a_path_since_deleted_names_no_path(tmp_path: Path) -> None:
    repo = repository(tmp_path)
    move(repo, GONE, NEW)
    git(repo, "rm", "--quiet", NEW)
    commit(repo, "delete new")
    assert fgraph(["shortfall"], repo).out == UNMOVED


def test_the_json_names_the_path_moved_to_only_when_git_moved_it(tmp_path: Path) -> None:
    repo = repository(tmp_path)
    move(repo, GONE, NEW)
    listed: Outcome = fgraph(["shortfall", "--format", "json"], repo)
    assert json.loads(listed.out)["kinds"][3] == {
        "kind": "standing-line-path-gone",
        "found": [
            {"bucket": None, "moved_to": NEW, "subject": "S-0001#1", "title": GONE},
        ],
    }


def test_a_gone_path_in_no_git_repository_is_listed_as_today(tmp_path: Path) -> None:
    fgraph(TERM, tmp_path, open_git=lambda _: None)
    fgraph(STORY, tmp_path, open_git=lambda _: None)
    fgraph(
        [
            "note",
            "S-0001",
            "--decision",
            "a rule",
            "--mark",
            "standing",
            "--about",
            "gate",
            "--governs",
            GONE,
        ],
        tmp_path,
        open_git=lambda _: None,
    )
    assert fgraph(["shortfall"], tmp_path, open_git=lambda _: None).out == UNMOVED
