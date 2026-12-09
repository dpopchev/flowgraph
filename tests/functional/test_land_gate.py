"""The criterion of the gate: a landing is refused while the gate of the record fails.

The record turns the development on with `[development] gate` set to a command that fails. Run
end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LANDING: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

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
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LAND_UNWORDED = ["land", "S-0001"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
FAILING = '[development]\nenabled = true\ngate = "exit 3"\n'
REFUSAL = 'S-0001 cannot land: development.gate = "exit 3" exited with status 3'
# The work of the branch is in the tree of main only once it is merged there.
SEES_THE_WORK = 'gate = "test -f work.txt"\n'
LACKS_THE_WORK = 'gate = "test ! -f work.txt"\n'
WAYS = [
    ('[development]\nenabled = true\nmerge = "merge-commit"\n', LAND),
    ('[development]\nenabled = true\nmerge = "squash"\n', LAND),
    ('[development]\nenabled = true\nmerge = "fast-forward"\n', LAND_UNWORDED),
]
WAY_IDS = ["merge-commit", "squash", "fast-forward"]


@dataclass(frozen=True)
class Landed:
    """A landing run: what it left, the commit main was on before it and the tip of the branch."""

    outcome: Outcome
    before: str
    tip: str


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, **LANDING)


def ready_to_land(tmp_path: Path, config: str) -> FakeGit:
    """The repository whose main holds that config.toml, holding a started Story ready to land.

    Its one Task is started in the worktree of its branch, the work of the Task is committed
    there and the Task is completed at that commit: the branch is three commits ahead of main.
    """
    repo = FakeGit(tmp_path / "project")
    record = repo.checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: gate the landings")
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
def gated(tmp_path: Path) -> FakeGit:
    """The repository whose main has a gate that fails, holding a started Story ready to land."""
    return ready_to_land(tmp_path, FAILING)


class TestALandOfAStartedStoryUnderAGateThatFails:
    @pytest.fixture
    def refused(self, gated: FakeGit) -> Landed:
        return land(LAND, gated)

    def test_land_exits_with_two_and_names_the_command_and_its_status(
        self, refused: Landed
    ) -> None:
        assert (refused.outcome.status, refused.outcome.err.splitlines()[-1:]) == (
            2,
            [f"fgraph: error: {REFUSAL}"],
        )

    def test_nothing_is_merged(self, refused: Landed, gated: FakeGit) -> None:
        assert (gated.heads["main"], gated.uncommitted(gated.checkout)) == (refused.before, [])

    def test_the_branch_stays_where_it_was(self, refused: Landed, gated: FakeGit) -> None:
        assert gated.heads[BRANCH] == refused.tip

    def test_the_worktree_of_the_branch_stays(self, refused: Landed, tmp_path: Path) -> None:
        assert (tmp_path / WORKTREE / "work.txt").is_file()

    def test_status_lists_the_story_under_in_progress_still(
        self, refused: Landed, gated: FakeGit
    ) -> None:
        assert fgraph(["status"], gated.checkout, gated).out == (
            f"Backlog (0)\nIn Progress (1)\n@ S-0001  1/1 T  {TITLE}\nCompleted (0)\n"
        )


@pytest.mark.parametrize(("config", "argv"), WAYS, ids=WAY_IDS)
def test_a_land_under_a_gate_that_fails_on_the_work_merged_leaves_main_and_the_branch(
    config: str, argv: list[str], tmp_path: Path
) -> None:
    repo = ready_to_land(tmp_path, f"{config}{LACKS_THE_WORK}")
    refused = land(argv, repo)
    assert (
        refused.outcome.status,
        repo.heads["main"],
        repo.uncommitted(repo.checkout),
        repo.heads[BRANCH],
    ) == (2, refused.before, [], refused.tip)


@pytest.mark.parametrize(("config", "argv"), WAYS, ids=WAY_IDS)
def test_a_land_under_a_gate_that_passes_on_the_work_merged_exits_with_zero(
    config: str, argv: list[str], tmp_path: Path
) -> None:
    repo = ready_to_land(tmp_path, f"{config}{SEES_THE_WORK}")
    assert fgraph(argv, repo.checkout, repo).status == 0


def test_a_land_under_a_gate_that_passes_lists_the_story_under_completed(tmp_path: Path) -> None:
    repo = ready_to_land(tmp_path, f"{WAYS[0][0]}{SEES_THE_WORK}")
    fgraph(LAND, repo.checkout, repo)
    merge = repo.commits[repo.heads["main"]].parents[0][:7]
    assert fgraph(["status"], repo.checkout, repo).out == (
        f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  S-0001  {merge}  {TITLE}\n"
    )


def test_the_output_of_the_gate_is_written_as_the_gate_wrote_it(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    repo = ready_to_land(tmp_path, '[development]\nenabled = true\ngate = "echo checked"\n')
    capfd.readouterr()
    fgraph(LAND, repo.checkout, repo)
    assert capfd.readouterr().out == "checked\n"
