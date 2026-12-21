"""The criterion of S-0370 through the server: a release names a Story an earlier one let through.

Run in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the development
on: the plan of the tool names the Story let through with the command of fgraph verify and tags
nothing, and the run that tags answers the line of the Story it verifies on its run.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a record", "--then", "it holds")
ADD_TAGGING = ["add", "story", "Tag the release", "--when", "fgraph release --yes runs", *CRITERION]
ADD_PLAIN = ["add", "story", "Change a state", "--when", "a change is made", *CRITERION]
ADD_RUNNING = [
    *("add", "story", "Tag the release", "--when", "fgraph release --version v0.1.0 runs"),
    *CRITERION,
]
LET_THROUGH = (
    "S-0001 Tag the release was let through by an earlier release with no answer: keep the answer"
    " with fgraph verify S-0001 --yes TEXT or --no TEXT"
)
VERIFIED_ON_RUN = (
    "S-0001 is verified on the run of v0.1.0: keep the answer with fgraph verify S-0001 --yes TEXT"
    " or --no TEXT"
)


def effects(repo: FakeGit) -> Effects:
    """The fake git of the repository, the configuration read, every check passing."""
    return {"open_git": repo.open_git, "load_config": read_config, **UNCHECKED}


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **UNCHECKED)


def land(repo: FakeGit, add: Sequence[str], verify: bool) -> None:
    """Add one Story and a Task, start, work and land it; verify it when asked."""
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
    if verify:
        fgraph(["verify", item, "--yes", "it holds"], checkout, repo)


def text_of(reply: dict) -> str:
    """The text of every item of the content of a tool reply, joined."""
    return "".join(item["text"] for item in reply["result"]["content"])


def call(repo: FakeGit, name: str, **arguments: str) -> dict:
    """The reply of the tool called with those arguments, in the checkout of the repository."""
    session = Session(repo.checkout, **effects(repo))
    return session.request(
        "tools/call",
        {"name": name, "arguments": {"directory": str(repo.checkout), **arguments}},
    )


@pytest.fixture
def untagged(tmp_path: Path) -> FakeGit:
    """The repository whose main has the development turned on, no tag yet."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    return repo


@pytest.fixture
def let_through(untagged: FakeGit) -> FakeGit:
    """S-0001 landed with a tagging When, let through by a release --yes; S-0002 landed verified."""
    land(untagged, ADD_TAGGING, verify=False)
    fgraph(["release", "--yes"], untagged.checkout, untagged)
    land(untagged, ADD_PLAIN, verify=True)
    return untagged


@pytest.fixture
def plan(let_through: FakeGit) -> dict:
    """The reply of the tool to the plain release, no flag, of the repository with a let-through."""
    return call(let_through, "release")


@pytest.fixture
def plan_cli(let_through: FakeGit) -> Outcome:
    """The plain release run as the command, for the plan it prints."""
    return fgraph(["release"], let_through.checkout, let_through)


@pytest.fixture
def tagged(untagged: FakeGit) -> dict:
    """The reply of the tool to the release at v0.1.0 of a Story whose When is that release."""
    land(untagged, ADD_RUNNING, verify=False)
    return call(untagged, "release", version="v0.1.0")


def test_the_plan_is_not_a_tool_error(plan: dict) -> None:
    assert plan["result"].get("isError") is not True


def test_the_plan_names_the_story_let_through(plan: dict) -> None:
    assert LET_THROUGH in text_of(plan)


def test_the_plan_tags_nothing(plan: dict, let_through: FakeGit) -> None:
    assert sorted(let_through.tags) == ["v0.1.0"]


def test_the_plan_answers_what_the_command_prints(plan: dict, plan_cli: Outcome) -> None:
    assert text_of(plan) == plan_cli.out


def test_the_run_that_tags_is_not_a_tool_error(tagged: dict) -> None:
    assert tagged["result"].get("isError") is not True


def test_the_run_that_tags_answers_the_line_of_the_story(tagged: dict) -> None:
    assert VERIFIED_ON_RUN in text_of(tagged)
