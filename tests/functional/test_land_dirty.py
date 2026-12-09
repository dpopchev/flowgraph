"""The criterion of a landing beside a dirty checkout: it is refused, with nothing merged.

A checkout of main is dirty when a tracked file is changed there and not committed, or a new file
is there that git neither tracks nor ignores. Run end to end through `run` on the fake of the
port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "work.txt",
    "--check",
    "make test",
]
MESSAGE = "feat: land the first Story"
LAND = ["land", "S-0001", "--message", MESSAGE]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
SQUASH = '[development]\nenabled = true\nmerge = "squash"\n'


def refusal(files: str) -> str:
    """The line of the refusal of a landing of S-0001 beside those dirty files."""
    return (
        "fgraph: error: S-0001 cannot land: the checkout of main holds changes not committed:"
        f" {files} -- nothing is merged; commit each or take it back"
    )


@dataclass(frozen=True)
class Landed:
    """A landing run: what it left, the commit main was on before it and the tip of the branch."""

    outcome: Outcome
    before: str
    tip: str


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, **UNCHECKED)


def ready_to_land(tmp_path: Path, config: str) -> FakeGit:
    """The repository whose main holds that config.toml, holding a started Story ready to land."""
    repo = FakeGit(tmp_path / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: say how a landing merges")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return repo


def land(argv: Sequence[str], repo: FakeGit) -> Landed:
    """Run the landing in the checkout, noting where main and the branch were before it."""
    before, tip = repo.heads["main"], repo.heads[BRANCH]
    return Landed(fgraph(argv, repo.checkout, repo), before, tip)


@pytest.fixture
def dirty(tmp_path: Path) -> FakeGit:
    """The repository ready to land, its checkout of main holding other.txt changed, uncommitted."""
    repo = ready_to_land(tmp_path, SQUASH)
    (repo.checkout / "other.txt").write_text("other work on main\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "feat: do other work on main")
    (repo.checkout / "other.txt").write_text("other work, changed again\n", encoding="utf-8")
    return repo


class TestALandingBesideATrackedFileChanged:
    @pytest.fixture
    def refused(self, dirty: FakeGit) -> Landed:
        return land(LAND, dirty)

    def test_land_exits_with_two_and_names_the_file(self, refused: Landed) -> None:
        assert (refused.outcome.status, refused.outcome.err.splitlines()[-1:]) == (
            2,
            [refusal("other.txt")],
        )

    def test_main_stays_where_it_was(self, refused: Landed, dirty: FakeGit) -> None:
        assert dirty.heads["main"] == refused.before

    def test_the_branch_stays(self, refused: Landed, dirty: FakeGit) -> None:
        assert BRANCH in dirty.heads


class TestALandingBesideANewFileGitDoesNotIgnore:
    def test_land_names_the_new_file_beside_the_changed_one(self, dirty: FakeGit) -> None:
        (dirty.checkout / "new.txt").write_text("a new file\n", encoding="utf-8")
        outcome = land(LAND, dirty).outcome
        assert outcome.err.splitlines()[-1:] == [refusal("new.txt, other.txt")]


def test_the_file_changed_stays_as_it_was_changed(dirty: FakeGit) -> None:
    land(LAND, dirty)
    assert dirty.uncommitted(dirty.checkout) == ["other.txt"]


def test_a_path_git_ignores_does_not_refuse_the_landing(tmp_path: Path) -> None:
    repo = ready_to_land(tmp_path, SQUASH)
    checkout = repo.checkout
    (checkout / ".gitignore").write_text("local/\n", encoding="utf-8")
    repo.ignore("local/")
    repo.commit_all(checkout, "chore: ignore local")
    (checkout / "local").mkdir()
    (checkout / "local" / "notes.txt").write_text("notes\n", encoding="utf-8")
    fgraph(["sync"], tmp_path / WORKTREE, repo)
    assert land(LAND, repo).outcome.status == 0
