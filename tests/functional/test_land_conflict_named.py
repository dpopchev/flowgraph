"""The criterion of B-0065: `fgraph land` of a branch that conflicts with main names its files.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, which
decides a conflict by the files both changed; no git process is started (F-0047#1). The gate is
set so the landing reaches its merge: a branch that conflicts with main is behind main too.

One test is kept on the real git, since a fake holds no MERGE_HEAD: test_main_holds_no_merge_held
runs `fgraph land` in a real repository whose identity comes from the environment.
"""

import subprocess
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake, fgraph_on_git
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {
    "run_check": lambda command, directory: 0,
    "run_red": lambda command, directory: 0,
    "run_gate": lambda command, directory: 0,
}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "notes.txt"]
ADD_TASK_CHECK = ["--check", "make test"]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = '[development]\nenabled = true\ngate = "true"\n'
WORK = "the work of the Task\n"
MAIN_CHANGE = "a change on main\n"
XFAIL = "B-0065: fgraph land names no file in conflict"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, **{**UNCHECKED, **effects})


def git(cwd: Path, *args: str) -> str:
    """The output of the real git command run in cwd, stripped; for the one kept test."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def last_line(err: str) -> str:
    """The last line of the error output, empty when there is none."""
    return "".join(err.splitlines()[-1:])


@pytest.fixture
def conflicting(tmp_path: Path) -> FakeGit:
    """The repository, where the branch of the started Story and main changed notes.txt.

    The Task of the Story is completed on its branch with its change to notes.txt, then main
    changes the same file otherwise and is committed, so the two conflict.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    (checkout / "notes.txt").write_text("the first line\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    for argv in ([*ADD_STORY], [*ADD_TASK, *ADD_TASK_CHECK], ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "notes.txt").write_text(WORK, encoding="utf-8")
    fgraph(["commit", "T-0001", "--message", "feat: change the notes"], worktree, repo)
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    (checkout / "notes.txt").write_text(MAIN_CHANGE, encoding="utf-8")
    repo.commit_all(checkout, "chore: change the notes on main", "notes.txt")
    return repo


@pytest.fixture
def real_conflicting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The same checkout of main in a real git repository, its identity from the environment."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    checkout = tmp_path / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    (checkout / "notes.txt").write_text("the first line\n", encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml", "notes.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    for argv in ([*ADD_STORY], [*ADD_TASK, *ADD_TASK_CHECK], ["start", "S-0001"]):
        fgraph_on_git(argv, checkout, **UNCHECKED)
    worktree = tmp_path / WORKTREE
    fgraph_on_git(["start", "T-0001"], worktree, **UNCHECKED)
    (worktree / "notes.txt").write_text(WORK, encoding="utf-8")
    fgraph_on_git(
        ["commit", "T-0001", "--message", "feat: change the notes"], worktree, **UNCHECKED
    )
    fgraph_on_git(
        ["complete", "T-0001", "--commit", git(worktree, "rev-parse", "HEAD")],
        worktree,
        **UNCHECKED,
    )
    (checkout / "notes.txt").write_text(MAIN_CHANGE, encoding="utf-8")
    git(checkout, "add", "notes.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: change the notes on main")
    return checkout


class TestALandOfABranchThatConflictsWithMain:
    @pytest.fixture
    def refused(self, conflicting: FakeGit) -> tuple[Outcome, str]:
        before = conflicting.heads["main"]
        return fgraph(LAND, conflicting.checkout, conflicting), before

    def test_land_exits_with_two(self, refused: tuple[Outcome, str]) -> None:
        assert refused[0].status == 2

    def test_main_holds_no_merge_held(self, real_conflicting: Path) -> None:
        fgraph_on_git(LAND, real_conflicting, **UNCHECKED)
        assert not (real_conflicting / ".git" / "MERGE_HEAD").exists()

    def test_main_does_not_move(self, refused: tuple[Outcome, str], conflicting: FakeGit) -> None:
        assert conflicting.heads["main"] == refused[1]

    def test_the_branch_of_the_story_is_not_merged(
        self, refused: tuple[Outcome, str], conflicting: FakeGit
    ) -> None:
        assert not conflicting.holds("main", conflicting.heads[BRANCH])

    def test_the_last_line_names_the_file_in_conflict(self, refused: tuple[Outcome, str]) -> None:
        assert "notes.txt" in last_line(refused[0].err)

    def test_the_last_line_names_fgraph_sync(self, refused: tuple[Outcome, str]) -> None:
        assert "fgraph sync" in last_line(refused[0].err)
