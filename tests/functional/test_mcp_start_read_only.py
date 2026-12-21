"""The criterion of B-0246 through the server: start refuses a Story naming a started file.

Run in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the development
on: the refusal of the tool is an error whose text is the last line the command prints, and a name
after Read only: in a Task that does not change the file lets the start go through.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
REFUSAL = (
    "fgraph: error: S-0002 cannot start: its Tasks name src/a.py, which the Tasks of S-0001,"
    " started, name too: land S-0001 first, or name src/a.py after Read only: in a Task that"
    " does not change it"
)


def story(title: str) -> list[str]:
    """The arguments that add a Story of that title."""
    return ["add", "story", title, *CRITERION]


def task(parent: str, output: str, *more: str) -> list[str]:
    """The arguments that add a Task of that Story whose expected output is that text."""
    return ["add", "task", "a task title", "--parent", parent, "--output", output, *more]


RECORD = (
    story("first title"),
    story("second title"),
    story("third title"),
    task("S-0001", "changed: src/a.py", "--check", "true"),
    task("S-0002", "changed: src/a.py", "--check", "true"),
    task(
        "S-0003",
        "changed: src/b.py",
        "--description",
        "Changes src/b.py. Read only: src/a.py.",
        "--check",
        "true",
    ),
)


def effects(repo: FakeGit) -> Effects:
    """The fake git of the repository, the configuration read, every check passing."""
    return {"open_git": repo.open_git, "load_config": read_config, **UNCHECKED}


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test: its checkout of main with the development on and the record."""
    repository = FakeGit(tmp_path / "project")
    record = repository.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repository.commit_all(repository.checkout, "chore: turn the development on")
    for argv in RECORD:
        fgraph_on_fake(argv, repository.checkout, repository, **UNCHECKED)
    fgraph_on_fake(["start", "S-0001"], repository.checkout, repository, **UNCHECKED)
    return repository


@pytest.fixture
def cli(repo: FakeGit) -> Outcome:
    """The start of S-0002 run as the command, for the line it prints."""
    return fgraph_on_fake(["start", "S-0002"], repo.checkout, repo, **UNCHECKED)


@pytest.fixture
def reply(repo: FakeGit) -> dict:
    """The reply of the tool to the start of S-0002, its Task naming src/a.py."""
    session = Session(repo.checkout, **effects(repo))
    return session.call("start", directory=str(repo.checkout), id="S-0002")


@pytest.fixture
def through(repo: FakeGit) -> dict:
    """The reply of the tool to the start of S-0003, its Task naming src/a.py after Read only."""
    session = Session(repo.checkout, **effects(repo))
    return session.call("start", directory=str(repo.checkout), id="S-0003")


def text(reply: dict) -> str:
    """The text of every item of the content of a tool reply, joined."""
    return "".join(item["text"] for item in reply["result"]["content"])


def test_the_refusal_is_a_tool_error(reply: dict) -> None:
    assert reply["result"].get("isError") is True


def test_the_refusal_names_the_file_of_the_started_story(reply: dict) -> None:
    assert text(reply) == REFUSAL


def test_the_tool_answers_the_line_the_command_prints(reply: dict, cli: Outcome) -> None:
    assert text(reply) == cli.err.splitlines()[-1]


def test_the_refused_start_makes_no_branch(reply: dict, repo: FakeGit) -> None:
    assert [name for name in repo.heads if name.startswith("wi/S-0002-")] == []


def test_the_read_only_name_lets_the_start_go_through(through: dict) -> None:
    assert through["result"].get("isError") is not True


def test_the_start_through_names_the_started_story(through: dict) -> None:
    assert text(through).startswith("started S-0003")
