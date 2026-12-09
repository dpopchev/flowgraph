"""The criterion of the trunk: a work item is developed on main, with no branch and no worktree.

A record whose `config.toml` holds `[development] enabled = true` and `mode = "trunk"`. Run end to
end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1).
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
TITLE = "Raise the Stories fgraph lists from 0 to 1"
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", TITLE, *CRITERION]
CHECKED = ("--output", "work.txt", "--check", "make test")
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", *CHECKED]
ADD_SECOND_STORY = ["add", "story", "Raise the Tasks fgraph lists from 0 to 1", *CRITERION]
ADD_SECOND_TASK = [
    *("add", "task", "another task title", "--parent", "S-0002"),
    *("--output", "work.txt", "--check", "make test"),
]
DEVELOPMENT = "[development]\nenabled = true\n"
TRUNK = '[development]\nenabled = true\nmode = "trunk"\n'
LAND_REFUSED = (
    "fgraph: error: S-0001 cannot land: development.mode = trunk makes no branch to land"
    " -- complete it with fgraph complete S-0001 --commit SHA"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str], **effects: Unpack[Effects]) -> Outcome:
    """Run each command in cwd in turn on the repository of the test; the outcome of the last."""
    outcomes = [fgraph(argv, cwd, repo, **effects) for argv in argvs]
    return outcomes[-1]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def repository(repo: FakeGit, config: str) -> Path:
    """The checkout of main whose record holds that config.toml, committed."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(path, "chore: configure the record")
    return path


def worked(checkout: Path, repo: FakeGit) -> str:
    """Start the Story and its Task, commit work on main, complete the Task; the commit."""
    runs(checkout, repo, ["start", "S-0001"], ["start", "T-0001"], **UNCHECKED)
    (checkout / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    sha = repo.commit_all(checkout, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", sha], checkout, repo, **UNCHECKED)
    return sha


def last_error(outcome: Outcome) -> str:
    """The last line of what the run wrote as an error."""
    return outcome.err.splitlines()[-1]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A git repository on main, the trunk, and a Story with one Task."""
    path = repository(repo, TRUNK)
    runs(path, repo, ADD_STORY, ADD_TASK, **UNCHECKED)
    return path


class TestAStoryStartedOnTheTrunk:
    @pytest.fixture
    def started(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["start", "S-0001"], checkout, repo, **UNCHECKED)

    def test_start_names_the_story_alone_and_writes_no_error(self, started: Outcome) -> None:
        assert started == Outcome(0, "started S-0001\n", "")

    def test_git_lists_main_as_the_one_branch(self, started: Outcome, repo: FakeGit) -> None:
        assert (started.status, list(repo.heads)) == (0, ["main"])

    def test_git_lists_one_work_tree(self, started: Outcome, repo: FakeGit) -> None:
        assert (started.status, len(repo.worktrees)) == (0, 1)


class TestAStoryWorkedAndCompletedOnTheTrunk:
    @pytest.fixture
    def done(self, checkout: Path, repo: FakeGit) -> tuple[Outcome, str]:
        sha = worked(checkout, repo)
        return fgraph(["complete", "S-0001", "--commit", sha], checkout, repo, **UNCHECKED), sha

    def test_complete_names_the_story_and_the_commit_of_main(
        self, done: tuple[Outcome, str]
    ) -> None:
        outcome, sha = done
        assert outcome == Outcome(0, f"completed S-0001 at {sha}\n", "")

    def test_status_lists_the_story_completed_at_that_commit(
        self, done: tuple[Outcome, str], checkout: Path, repo: FakeGit
    ) -> None:
        _, sha = done
        assert (
            f"  S-0001  {sha}  {TITLE}"
            in fgraph(["status"], checkout, repo, **UNCHECKED).out.splitlines()
        )

    def test_the_completion_is_the_commit_of_main(
        self, done: tuple[Outcome, str], repo: FakeGit
    ) -> None:
        assert repo.at("main").message == "fgraph: complete S-0001 in the record"

    def test_git_lists_main_as_the_one_branch_and_one_work_tree(
        self, done: tuple[Outcome, str], repo: FakeGit
    ) -> None:
        assert (done[0].status, list(repo.heads), len(repo.worktrees)) == (0, ["main"], 1)


def test_land_exits_with_two_naming_the_key(checkout: Path, repo: FakeGit) -> None:
    worked(checkout, repo)
    refused = fgraph(["land", "S-0001", "--message", "feat: land"], checkout, repo, **UNCHECKED)
    assert (refused.status, last_error(refused)) == (2, LAND_REFUSED)


def test_land_moves_nothing_on_main(checkout: Path, repo: FakeGit) -> None:
    worked(checkout, repo)
    before = repo.at("main").sha
    refused = fgraph(["land", "S-0001", "--message", "feat: land"], checkout, repo, **UNCHECKED)
    assert (last_error(refused), repo.at("main").sha) == (LAND_REFUSED, before)


def test_a_feature_started_on_the_trunk_names_its_first_story(
    checkout: Path, repo: FakeGit
) -> None:
    started = runs(
        checkout,
        repo,
        ["add", "feature", "a feature title", "--criterion", "a criterion"],
        ["add", "story", "another title", *CRITERION, "--parent", "F-0001"],
        [*("add", "task", "a task title", "--parent", "S-0002"), *CHECKED],
        ["start", "F-0001"],
        **UNCHECKED,
    )
    assert started == Outcome(0, "started F-0001 with S-0002\n", "")


def test_a_branch_of_the_story_that_is_there_does_not_refuse_the_start(
    checkout: Path, repo: FakeGit
) -> None:
    repo.heads["wi/S-0001-raise-the-stories-fgraph"] = repo.at("main").sha
    assert fgraph(["start", "S-0001"], checkout, repo, **UNCHECKED) == Outcome(
        0, "started S-0001\n", ""
    )


def test_a_second_story_is_not_started_beside_the_first(checkout: Path, repo: FakeGit) -> None:
    refused = runs(
        checkout,
        repo,
        ADD_SECOND_STORY,
        ADD_SECOND_TASK,
        ["start", "S-0001"],
        ["start", "S-0002"],
        **UNCHECKED,
    )
    assert (refused.status, last_error(refused)) == (
        2,
        "fgraph: error: S-0002 cannot start: development.parallel = 1, started already: S-0001",
    )


def test_config_show_lists_the_mode_after_the_parallel_limit(checkout: Path, repo: FakeGit) -> None:
    lines = fgraph(["config", "show"], checkout, repo, **UNCHECKED).out.splitlines()
    keys = ("development.parallel", "development.mode")
    assert [line for line in lines if line.startswith(keys)] == [
        "development.parallel = 1",
        'development.mode = "trunk"',
    ]


def test_config_set_writes_the_mode(repo: FakeGit) -> None:
    path = repository(repo, DEVELOPMENT)
    assert fgraph(
        ["config", "set", "development.mode", "trunk"], path, repo, **UNCHECKED
    ) == Outcome(0, 'set development.mode = "trunk"\n', "")


def test_a_parallel_limit_above_one_beside_the_trunk_is_refused(repo: FakeGit) -> None:
    path = repository(repo, f"{TRUNK}parallel = 2\n")
    refused = fgraph(["status"], path, repo, **UNCHECKED)
    ending = (
        "development.parallel is 2 while development.mode is trunk:"
        " the trunk holds one started work item at a time"
    )
    assert (refused.status, last_error(refused).endswith(ending)) == (2, True)


def test_a_start_with_the_mode_left_out_makes_its_branch(repo: FakeGit) -> None:
    path = repository(repo, DEVELOPMENT)
    started = runs(path, repo, ADD_STORY, ADD_TASK, ["start", "S-0001"], **UNCHECKED)
    assert started.out.splitlines()[1].startswith("branch wi/S-0001-")
