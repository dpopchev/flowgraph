"""The criterion of B-0247 through the server: complete on main names the landing of a Story.

Run in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the development
on: a Story whose Task its worktree completed is refused on main by the tool, as an error whose
text is the last line the command prints, and the Story stays started.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

ADD_STORY = [
    *("add", "story", "Raise the Stories fgraph lists from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task", "--parent", "S-0001"),
    *("--output", "an output", "--check", "true"),
]
SLUG = "S-0001-raise-the-stories-fgraph"
REFUSAL = (
    "fgraph: error: S-0001 has its Tasks completed in its worktree: fgraph land S-0001 completes it"
)


def effects(repo: FakeGit) -> Effects:
    """The fake git of the repository, the configuration read, every check passing."""
    return {"open_git": repo.open_git, "load_config": read_config, **UNCHECKED}


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test: its checkout of main with the development on, S-0001 started."""
    repository = FakeGit(tmp_path / "project")
    record = repository.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repository.commit_all(repository.checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph_on_fake(argv, repository.checkout, repository, **UNCHECKED)
    return repository


@pytest.fixture
def completed(repo: FakeGit) -> str:
    """T-0001 started and completed in the worktree of S-0001; the sha of main, to complete with."""
    worktree = repo.checkout.parent / "project.worktrees" / SLUG
    fgraph_on_fake(["start", "T-0001"], worktree, repo, **UNCHECKED)
    fgraph_on_fake(
        ["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo, **UNCHECKED
    )
    return repo.head(repo.checkout).sha


@pytest.fixture
def reply(repo: FakeGit, completed: str) -> dict:
    """The reply of the tool to complete S-0001 on main, its Task completed in the worktree."""
    session = Session(repo.checkout, **effects(repo))
    return session.call("complete", directory=str(repo.checkout), id="S-0001", commit=completed)


@pytest.fixture
def cli(repo: FakeGit, completed: str) -> Outcome:
    """The same complete run as the command on main, for the line it prints."""
    return fgraph_on_fake(
        ["complete", "S-0001", "--commit", completed], repo.checkout, repo, **UNCHECKED
    )


def text(reply: dict) -> str:
    """The text of every item of the content of a tool reply, joined."""
    return "".join(item["text"] for item in reply["result"]["content"])


def test_the_refusal_is_a_tool_error(reply: dict) -> None:
    assert reply["result"].get("isError") is True


def test_the_refusal_names_the_landing(reply: dict) -> None:
    assert text(reply) == REFUSAL


def test_the_tool_answers_the_line_the_command_prints(reply: dict, cli: Outcome) -> None:
    assert text(reply) == cli.err.splitlines()[-1]


def test_the_story_stays_started_through_the_tool(reply: dict, repo: FakeGit) -> None:
    shown = fgraph_on_fake(["show", "S-0001"], repo.checkout, repo, **UNCHECKED).out
    assert "  bucket       in-progress\n" in shown
