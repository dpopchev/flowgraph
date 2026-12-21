"""The plan of a plain release through the server spells the plural of each kind it names.

Run in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the development
on: the plan of the tool holds Stories for two Stories, Bugs for two Bugs, and a Story for one.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_BUG = [
    *("add", "bug", "Stop the plan saying the wrong plural"),
    *("--observed", "the wrong plural", "--expected", "the right plural"),
    *("--test", "tests/functional/test_mcp_release_plural.py::test_two_bugs"),
    *("--seen-on", "v0.1.0"),
]
TWO_STORIES = "next v0.1.0 (minor: S-0001, S-0002 are Stories)"
ONE_STORY = "next v0.1.0 (minor: S-0001 is a Story)"
TWO_BUGS = "B-0001, B-0002 are Bugs"


def effects(repo: FakeGit) -> Effects:
    """The fake git of the repository, the configuration read, every check passing."""
    return {"open_git": repo.open_git, "load_config": read_config, **UNCHECKED}


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def land(repo: FakeGit, add: Sequence[str]) -> None:
    """Add one work item and a Task, start, work and land it, then verify it."""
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


def text_of(reply: dict) -> str:
    """The text of every item of the content of a tool reply, joined."""
    return "".join(item["text"] for item in reply["result"]["content"])


def planned(repo: FakeGit) -> dict:
    """The reply of the tool to the plain release, no flag, of the repository of the test."""
    session = Session(repo.checkout, **effects(repo))
    return session.request(
        "tools/call", {"name": "release", "arguments": {"directory": str(repo.checkout)}}
    )


@pytest.fixture
def fresh(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on and no tag yet."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


@pytest.fixture
def two_stories(fresh: FakeGit) -> FakeGit:
    """Two Stories landed and verified, no tag yet."""
    land(fresh, ADD_STORY)
    land(fresh, ADD_STORY)
    return fresh


@pytest.fixture
def two_stories_plan(two_stories: FakeGit) -> dict:
    """The reply of the tool to the plan of two Stories."""
    return planned(two_stories)


@pytest.fixture
def two_stories_cli(two_stories: FakeGit) -> Outcome:
    """The plan of two Stories run as the command, for the plan it prints."""
    return fgraph(["release"], two_stories.checkout, two_stories)


@pytest.fixture
def one_story_plan(fresh: FakeGit) -> dict:
    """The reply of the tool to the plan of one Story, landed and verified."""
    land(fresh, ADD_STORY)
    return planned(fresh)


@pytest.fixture
def two_bugs_plan(fresh: FakeGit) -> dict:
    """The reply of the tool to the plan of two Bugs, landed and verified."""
    land(fresh, ADD_BUG)
    land(fresh, ADD_BUG)
    return planned(fresh)


def test_two_stories_are_spelled_stories(two_stories_plan: dict) -> None:
    assert TWO_STORIES in text_of(two_stories_plan)


def test_the_plan_of_two_stories_answers_what_the_command_prints(
    two_stories_plan: dict, two_stories_cli: Outcome
) -> None:
    assert text_of(two_stories_plan) == two_stories_cli.out


def test_one_story_is_spelled_a_story(one_story_plan: dict) -> None:
    assert ONE_STORY in text_of(one_story_plan)


def test_two_bugs_are_spelled_bugs(two_bugs_plan: dict) -> None:
    assert TWO_BUGS in text_of(two_bugs_plan)
