"""The criterion of S-0151: `fgraph land` prints the criterion to run on main after landed.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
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
ADD_UPKEEP = ["add", "upkeep", "Keep the Stories fgraph lists", *CRITERION]
ADD_BUG = [
    "add",
    "bug",
    "a bug title",
    "--observed",
    "it fails",
    "--expected",
    "it works",
    "--steps",
    "fgraph init",
    "--seen-on",
    "fgraph 0.37.0",
]
ADD_SPIKE = [
    "add",
    "spike",
    "a spike title",
    "--hypothesis",
    "Can one file hold it?",
    "--description",
    "falsified by: x\nbudget: one run",
]
ADD_WRAPPED = [
    "add",
    "story",
    "a story title",
    "--given",
    "a state",
    "--when",
    "an action\n  over two lines",
    "--then",
    "another",
]
RUN = "run: an action -> another"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def merge_of(repo: FakeGit) -> str:
    """The short sha of the commit main was on before the write that completes the landing."""
    return repo.commits[repo.heads["main"]].parents[0][:7]


def landed(repo: FakeGit, add: Sequence[str], *closing: str) -> Outcome:
    """Add the work item with one Task, start it, do the Task on its branch and land it.

    The closing arguments go to fgraph land after its message: a Spike takes its decision.
    """
    checkout = repo.checkout
    item = fgraph(add, checkout, repo).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = fgraph(
        [*add_task, *([] if item.startswith("Q-") else ["--check", "make test"])], checkout, repo
    ).out.split()[1]
    started = fgraph(["start", item], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", task], worktree, repo)
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do the work of {item}")
    fgraph(["complete", task, "--commit", done], worktree, repo)
    return fgraph(["land", item, "--message", f"feat: land {item}", *closing], checkout, repo)


@pytest.fixture
def project(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on, nothing added yet."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


class TestAStoryLanded:
    @pytest.fixture
    def landing(self, project: FakeGit) -> Outcome:
        return landed(project, ADD_STORY)

    def test_the_output_names_the_story_and_the_criterion_to_run(
        self, landing: Outcome, project: FakeGit
    ) -> None:
        assert landing.out == f"landed S-0001 at {merge_of(project)}\n{RUN}\n"

    def test_the_second_line_is_the_run_line(self, landing: Outcome) -> None:
        assert (landing.status, landing.out.splitlines()[1]) == (0, RUN)


def test_an_upkeep_landed_prints_its_run_line_second(project: FakeGit) -> None:
    upkeep = landed(project, ADD_UPKEEP)
    assert (upkeep.status, upkeep.out.splitlines()[1]) == (0, RUN)


def test_a_bug_landed_prints_its_expected_as_the_run_line(project: FakeGit) -> None:
    bug = landed(project, ADD_BUG)
    assert (bug.status, bug.out.splitlines()[1]) == (0, "run: it works")


def test_a_when_over_two_lines_is_printed_on_one(project: FakeGit) -> None:
    wrapped = landed(project, ADD_WRAPPED)
    assert (wrapped.status, wrapped.out.splitlines()[1]) == (
        0,
        "run: an action over two lines -> another",
    )


def test_a_spike_landed_with_its_decision_prints_no_run_line(project: FakeGit) -> None:
    spike = landed(project, ADD_SPIKE, "--decision", "a decision", "--answer", "yes")
    assert spike.out == f"landed Q-0001 at {merge_of(project)}\n"


def test_a_story_completed_on_main_prints_only_the_completed_line(project: FakeGit) -> None:
    checkout = project.checkout
    fgraph(ADD_STORY, checkout, project)
    add_task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "work.txt"]
    fgraph([*add_task, "--check", "make test"], checkout, project)
    started = fgraph(["start", "S-0001"], checkout, project).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", "T-0001"], worktree, project)
    (worktree / "work.txt").write_text("the work\n", encoding="utf-8")
    work = project.commit_all(worktree, "feat: do the work")
    fgraph(["complete", "T-0001", "--commit", work], worktree, project)
    project.fast_forward(checkout, "wi/S-0001-raise-the-stories-fgraph")
    head = project.head(worktree).sha
    completed = fgraph(["complete", "S-0001", "--commit", head], checkout, project)
    assert completed.out == f"completed S-0001 at {head}\n"
