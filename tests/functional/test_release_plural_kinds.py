"""The plan of a plain release spells the plural of each kind it names: Stories, Bugs, a Story.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_BUG = [
    "add",
    "bug",
    "Stop the plan saying the wrong plural",
    "--observed",
    "the wrong plural",
    "--expected",
    "the right plural",
    "--test",
    "tests/functional/test_release_plural_kinds.py::test_two_bugs",
    "--seen-on",
    "v0.1.0",
]
PLAN = "tag with --yes, --patch, --minor or --version"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def land(repo: FakeGit, add: Sequence[str]) -> None:
    """Add one work item and a Task, start, work and land it, then keep the yes of its closing."""
    checkout = repo.checkout
    item = fgraph(add, checkout, repo).out.split()[1]
    add_task = ["add", "task", "a task title", "--parent", item, "--output", f"{item}.txt"]
    task = fgraph([*add_task, "--check", "make test"], checkout, repo).out.split()[1]
    started = fgraph(["start", item], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    fgraph(["start", task], worktree, repo)
    (worktree / f"{item}.txt").write_text(f"the work of {item}\n", encoding="utf-8")
    done = repo.commit_all(worktree, f"feat: do the work of {item}")
    fgraph(["complete", task, "--commit", done], worktree, repo)
    fgraph(["land", item, "--message", f"feat: land {item}"], checkout, repo)
    fgraph(["verify", item, "--yes", "it holds"], checkout, repo)


@pytest.fixture
def fresh(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on and no tag yet."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


def test_two_stories_are_spelled_stories(fresh: FakeGit) -> None:
    land(fresh, ADD_STORY)
    land(fresh, ADD_STORY)
    planned = fgraph(["release"], fresh.checkout, fresh)
    assert planned.out == f"next v0.1.0 (minor: S-0001, S-0002 are Stories); {PLAN}\n"


def test_one_story_is_a_story(fresh: FakeGit) -> None:
    land(fresh, ADD_STORY)
    planned = fgraph(["release"], fresh.checkout, fresh)
    assert planned.out == f"next v0.1.0 (minor: S-0001 is a Story); {PLAN}\n"


def test_two_bugs_are_spelled_bugs(fresh: FakeGit) -> None:
    land(fresh, ADD_BUG)
    land(fresh, ADD_BUG)
    planned = fgraph(["release"], fresh.checkout, fresh)
    assert "B-0001, B-0002 are Bugs" in planned.out
