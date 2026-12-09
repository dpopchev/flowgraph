"""The criterion of S-0099: under `development.approver = "developer"` `fgraph land` waits.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, whose
origin tracks main; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
CONFIG = ".fgraph/config.toml"
DEVELOPMENT = "[development]\nenabled = true\n"
HELD = (
    "fgraph: error: S-0001 cannot land: development.approver = developer, the landing waits "
    "for the developer -- run fgraph land S-0001 --approved once the developer approves it"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def last_line(text: str) -> str:
    """The last line of a text, empty when it has none."""
    lines = text.splitlines()
    return lines[-1] if lines else ""


def ready(tmp_path: Path, delivery: str) -> FakeGit:
    """The repository whose main tracks the origin, a started Story ready to land, delivery set.

    The commit that turns the development on is pushed; the start of the Story, the work of its
    one Task, completed on its worktree branch, and the commit that writes the delivery table
    into the configuration are not, and that last commit is made only when delivery is not "".
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / CONFIG
    config.parent.mkdir()
    config.write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    if delivery:
        config.write_text(f"{DEVELOPMENT}{delivery}", encoding="utf-8")
        repo.commit_all(checkout, "chore: set the delivery", CONFIG)
    return repo


class TestALandingHeldForTheDeveloper:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, 'approver = "developer"\n')

    @pytest.fixture
    def before(self, repo: FakeGit) -> str:
        return repo.heads["main"]

    @pytest.fixture
    def held(self, repo: FakeGit) -> Outcome:
        return fgraph(LAND, repo.checkout, repo)

    def test_land_exits_with_two(self, held: Outcome) -> None:
        assert (held.status, last_line(held.err)) == (2, HELD)

    def test_land_writes_no_output(self, held: Outcome) -> None:
        assert (last_line(held.err), held.out) == (HELD, "")

    def test_nothing_is_merged_nor_written(self, held: Outcome, repo: FakeGit, before: str) -> None:
        assert (
            last_line(held.err),
            repo.heads["main"],
            repo.uncommitted(repo.checkout),
        ) == (HELD, before, [])

    def test_the_branch_and_the_story_are_as_they_were(self, held: Outcome, repo: FakeGit) -> None:
        assert (
            repo.find_worktree(BRANCH) is not None,
            fgraph(["show", "S-0001"], repo.checkout, repo).out.splitlines()[1],
        ) == (True, "  bucket       in-progress")


class TestALandingTheDeveloperApproved:
    @pytest.fixture
    def repo(self, tmp_path: Path) -> FakeGit:
        return ready(tmp_path, 'approver = "developer"\n')

    @pytest.fixture
    def landed(self, repo: FakeGit) -> Outcome:
        return fgraph([*LAND, "--approved"], repo.checkout, repo)

    def test_land_with_approved_lands_it(self, landed: Outcome, repo: FakeGit) -> None:
        merge = repo.commits[repo.heads["main"]].parents[0]
        assert (landed.status, landed.out.splitlines()[0]) == (0, f"landed S-0001 at {merge[:7]}")

    def test_main_holds_the_write_that_completes_the_story(
        self, landed: Outcome, repo: FakeGit
    ) -> None:
        assert repo.head(repo.checkout).message == "fgraph: complete S-0001 in the record"


def test_with_approver_agent_the_landing_needs_no_flag(tmp_path: Path) -> None:
    repo = ready(tmp_path, 'approver = "agent"\n')
    assert fgraph(LAND, repo.checkout, repo).status == 0


def test_with_approver_agent_the_flag_changes_nothing(tmp_path: Path) -> None:
    repo = ready(tmp_path, 'approver = "agent"\n')
    assert fgraph([*LAND, "--approved"], repo.checkout, repo).status == 0


def test_a_development_off_names_enabled_and_not_the_approver(tmp_path: Path) -> None:
    repo = ready(tmp_path, 'approver = "developer"\n')
    (repo.checkout / CONFIG).write_text(
        '[development]\nenabled = false\napprover = "developer"\n',
        encoding="utf-8",
    )
    error = last_line(fgraph(LAND, repo.checkout, repo).err)
    assert ("development.enabled" in error, "approver" in error) == (True, False)


class TestTheKeyOfTheConfiguration:
    def test_config_show_lists_the_developer(self, tmp_path: Path) -> None:
        repo = ready(tmp_path, 'approver = "developer"\n')
        lines = fgraph(["config", "show"], repo.checkout, repo).out.splitlines()
        assert 'development.approver = "developer"' in lines

    def test_config_show_lists_the_agent_by_default(self, tmp_path: Path) -> None:
        repo = ready(tmp_path, "")
        lines = fgraph(["config", "show"], repo.checkout, repo).out.splitlines()
        assert 'development.approver = "agent"' in lines

    def test_config_set_writes_the_developer(self, tmp_path: Path) -> None:
        repo = ready(tmp_path, "")
        outcome = fgraph(
            ["config", "set", "development.approver", "developer"], repo.checkout, repo
        )
        assert outcome == Outcome(0, 'set development.approver = "developer"\n', "")

    def test_a_word_that_is_neither_is_refused(self, tmp_path: Path) -> None:
        repo = ready(tmp_path, 'approver = "team"\n')
        outcome = fgraph(["status"], repo.checkout, repo)
        assert (
            outcome.status,
            last_line(outcome.err).endswith(
                'development.approver is "team": it takes agent or developer'
            ),
        ) == (2, True)


def test_without_the_key_the_landing_exits_zero(tmp_path: Path) -> None:
    repo = ready(tmp_path, "")
    assert fgraph(LAND, repo.checkout, repo).status == 0
