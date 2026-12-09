"""The criterion of a landing by squash: main gains one commit holding the work of the branch.

The record turns the development on with `[development] merge = "squash"`; beside it, a landing
by `fast-forward` and the message each way of merging takes. Run end to end through `run` on the
fake of the port of git, tests/functional/fake_git.py, never the real git (F-0047#1).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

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
LAND_UNWORDED = ["land", "S-0001"]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
RECORD_COMMIT = "fgraph: complete S-0001 in the record"
MERGE_COMMIT = '[development]\nenabled = true\nmerge = "merge-commit"\n'
SQUASH = '[development]\nenabled = true\nmerge = "squash"\n'
FAST_FORWARD = '[development]\nenabled = true\nmerge = "fast-forward"\n'


@dataclass(frozen=True)
class Landed:
    """A landing run: what it left, the commit main was on before it and the tip of the branch."""

    outcome: Outcome
    before: str
    tip: str


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, run_check=lambda command, directory: 0)


def ready_to_land(tmp_path: Path, config: str) -> FakeGit:
    """The repository whose main holds that config.toml and a started Story ready to land.

    Its one Task is started in the worktree of its branch, the work of the Task is committed
    there and the Task is completed at that commit: the branch is three commits ahead of main.
    """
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


def since(sha: str, repo: FakeGit) -> list[str]:
    """The messages of the commits main gained since that one, the last first."""
    listed = repo.subjects("main")
    return [message for _, message in listed[[each for each, _ in listed].index(sha) + 1 :]][::-1]


@pytest.fixture
def ready(tmp_path: Path) -> FakeGit:
    """The repository under merge = squash, holding a started Story ready to land."""
    return ready_to_land(tmp_path, SQUASH)


@pytest.fixture
def forward(tmp_path: Path) -> FakeGit:
    """The repository under merge = fast-forward, holding a started Story ready to land."""
    return ready_to_land(tmp_path, FAST_FORWARD)


class TestAStoryLandedBySquash:
    @pytest.fixture
    def landed(self, ready: FakeGit) -> Landed:
        return land(LAND, ready)

    def test_land_exits_with_zero(self, landed: Landed) -> None:
        assert landed.outcome.status == 0

    def test_main_gains_one_commit_worded_by_the_developer_before_that_of_the_record(
        self, landed: Landed, ready: FakeGit
    ) -> None:
        assert since(landed.before, ready) == [RECORD_COMMIT, MESSAGE]

    def test_the_one_parent_of_that_commit_is_the_commit_main_was_on(
        self, landed: Landed, ready: FakeGit
    ) -> None:
        assert ready.at("main^").parents == (landed.before,)

    def test_that_commit_holds_the_work_of_the_branch(self, landed: Landed, ready: FakeGit) -> None:
        assert ready.at("main^").tree == ready.at(landed.tip).tree

    def test_land_names_the_story_and_that_commit(self, landed: Landed, ready: FakeGit) -> None:
        commit = ready.at("main^").sha[:7]
        assert landed.outcome.out == f"landed S-0001 at {commit}\nrun: an action -> another\n"

    def test_status_lists_it_under_completed_with_that_commit(
        self, landed: Landed, ready: FakeGit
    ) -> None:
        commit = ready.at("main^").sha[:7]
        assert fgraph(["status"], ready.checkout, ready).out == (
            f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  S-0001  {commit}  {TITLE}\n"
        )

    def test_the_worktree_of_the_branch_is_removed(self, landed: Landed, tmp_path: Path) -> None:
        assert not (tmp_path / WORKTREE).exists()

    def test_the_branch_is_removed(self, landed: Landed, ready: FakeGit) -> None:
        assert list(ready.heads) == ["main"]

    def test_nothing_is_left_to_commit(self, landed: Landed, ready: FakeGit) -> None:
        assert ready.uncommitted(ready.checkout) == []


class TestAStoryLandedByFastForward:
    @pytest.fixture
    def landed(self, forward: FakeGit) -> Landed:
        return land(LAND_UNWORDED, forward)

    def test_land_exits_with_zero(self, landed: Landed) -> None:
        assert landed.outcome.status == 0

    def test_main_moves_to_the_tip_of_the_branch_before_the_commit_of_the_record(
        self, landed: Landed, forward: FakeGit
    ) -> None:
        assert forward.at("main^").sha == landed.tip

    def test_main_gains_no_commit_but_that_of_the_record(
        self, landed: Landed, forward: FakeGit
    ) -> None:
        assert since(landed.tip, forward) == [RECORD_COMMIT]

    def test_land_names_the_story_and_the_tip_of_the_branch(
        self, landed: Landed, forward: FakeGit
    ) -> None:
        tip = landed.tip[:7]
        assert landed.outcome.out == f"landed S-0001 at {tip}\nrun: an action -> another\n"

    def test_status_lists_it_under_completed_with_the_tip_of_the_branch(
        self, landed: Landed, forward: FakeGit
    ) -> None:
        tip = landed.tip[:7]
        assert fgraph(["status"], forward.checkout, forward).out == (
            f"Backlog (0)\nIn Progress (0)\nCompleted (1)\n  S-0001  {tip}  {TITLE}\n"
        )

    def test_the_worktree_of_the_branch_is_removed(self, landed: Landed, tmp_path: Path) -> None:
        assert not (tmp_path / WORKTREE).exists()

    def test_the_branch_is_removed(self, landed: Landed, forward: FakeGit) -> None:
        assert list(forward.heads) == ["main"]

    def test_nothing_is_left_to_commit(self, landed: Landed, forward: FakeGit) -> None:
        assert forward.uncommitted(forward.checkout) == []


class TestALandByFastForwardOntoAMainHoldingACommitTheBranchLacks:
    @pytest.fixture
    def refused(self, forward: FakeGit) -> Landed:
        (forward.checkout / "other.txt").write_text("other work on main\n", encoding="utf-8")
        forward.commit_all(forward.checkout, "feat: do other work on main")
        return land(LAND_UNWORDED, forward)

    def test_land_exits_with_two_and_names_the_commit_of_main(self, refused: Landed) -> None:
        assert (refused.outcome.status, refused.outcome.err.splitlines()[-1:]) == (
            2,
            [
                "fgraph: error: S-0001 cannot land by fast-forward:"
                f" main holds a commit {BRANCH} lacks"
                f" -- rebase {BRANCH} on main or merge main into it"
            ],
        )

    def test_nothing_is_merged(self, refused: Landed, forward: FakeGit) -> None:
        assert (forward.heads["main"], forward.uncommitted(forward.checkout)) == (
            refused.before,
            [],
        )

    def test_the_branch_stays_where_it_was(self, refused: Landed, forward: FakeGit) -> None:
        assert forward.heads[BRANCH] == refused.tip


@pytest.mark.parametrize(
    ("config", "word"),
    [(MERGE_COMMIT, "merge-commit"), (SQUASH, "squash")],
    ids=["merge-commit", "squash"],
)
def test_a_land_that_makes_a_commit_exits_with_two_without_a_message_and_names_it(
    config: str, word: str, tmp_path: Path
) -> None:
    repo = ready_to_land(tmp_path, config)
    outcome = fgraph(LAND_UNWORDED, repo.checkout, repo)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [
            "fgraph: error: S-0001 cannot land without --message:"
            f" development.merge = {word} makes a commit to word"
        ],
    )


def test_a_land_by_fast_forward_exits_with_two_with_a_message_and_names_it(
    forward: FakeGit,
) -> None:
    outcome = fgraph(LAND, forward.checkout, forward)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        [
            "fgraph: error: S-0001 cannot land with --message:"
            " development.merge = fast-forward makes no commit to word"
        ],
    )


def test_a_land_by_fast_forward_refused_with_a_message_merges_nothing(forward: FakeGit) -> None:
    refused = land(LAND, forward)
    assert (forward.heads["main"], forward.heads[BRANCH]) == (refused.before, refused.tip)
