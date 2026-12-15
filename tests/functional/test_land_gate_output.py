"""The criterion of U-0130: a tool land under a failing gate answers the gate's last lines.

Run in process through Session on the fake git of tests/functional/fake_git.py, with the gate of
the server, run_gate_tail. The gate of the record prints the numbers 1 to 25 and exits with 3 once
the flag file of the test is written, and passes before it, so the Task of the Story commits and
completes under a passing gate. The reply of the tool land is a tool error that holds the last 20
lines the gate printed, then the refusal line; main does not move.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.development.gate import run_gate_tail
from tests.functional.command import Effects, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "Raise the Stories fgraph lists from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "changed: work.txt", "--check", "test -f work.txt"),
]
LEAF = "S-0001-raise-the-stories-fgraph"
MESSAGE = "feat: the work of T-0001"
LAND_MESSAGE = "feat: land the first Story"
LAST_LINES = [str(number) for number in range(6, 26)]


def gate_of(flag: Path) -> str:
    """The gate of the record: 25 lines and status 3 while the flag file is there, else passing."""
    return f"if [ -e {flag} ]; then seq 1 25; exit 3; fi"


@dataclass(frozen=True)
class Project:
    """A fake git repository whose gate fails once its flag file is written, and its worktree."""

    repo: FakeGit
    flag: Path

    @property
    def path(self) -> Path:
        """The checkout of main."""
        return self.repo.checkout

    @property
    def worktree(self) -> Path:
        """The worktree of S-0001, beside the project."""
        return self.path.parent / f"{self.path.name}.worktrees" / LEAF

    @property
    def effects(self) -> Effects:
        """The configuration read, every check passing, the gate of the server and the fake git."""
        return {
            "open_git": self.repo.open_git,
            "load_config": read_config,
            "run_check": lambda command, directory: 0,
            "run_gate": run_gate_tail,
        }


@dataclass(frozen=True)
class Attempt:
    """The reply of the tool land, and the sha of main before and after it."""

    reply: dict[str, Any]
    gate: str
    before: str
    after: str


def make_project(parent: Path) -> Project:
    """A repository whose development is on with its gate, a Story with its Task planned."""
    made = Project(FakeGit(parent / "project"), parent / "gate-fails.flag")
    (made.path / ".fgraph").mkdir()
    config = f"[development]\nenabled = true\ngate = {json.dumps(gate_of(made.flag))}\n"
    (made.path / ".fgraph" / "config.toml").write_text(config, "utf-8")
    made.repo.commit_all(made.path, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK):
        outcome = fgraph_on_fake(argv, made.path, made.repo, **made.effects)
        assert outcome.status == 0
    return made


def started(project: Project) -> Session:
    """A session of fgraph mcp on the project, with the Story and its Task started."""
    session = Session(project.path, **project.effects)
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    session.call("start", directory=str(project.path), id="S-0001", agent="sonnet-a1")
    session.call("start", directory=str(project.worktree), id="T-0001")
    return session


def attempt(project: Project) -> Attempt:
    """The Task committed and completed under a passing gate, then the land under a failing one."""
    session = started(project)
    tree = str(project.worktree)
    (project.worktree / "work.txt").write_text("the work of T-0001\n", encoding="utf-8")
    session.call("commit", directory=tree, id="T-0001", message=MESSAGE)
    done = project.repo.head(project.worktree).sha
    session.call("complete", directory=tree, id="T-0001", commit=done)
    project.flag.write_text("the gate fails\n", encoding="utf-8")
    before = project.repo.heads["main"]
    reply = session.call("land", directory=str(project.path), id="S-0001", message=LAND_MESSAGE)
    return Attempt(reply, gate_of(project.flag), before, project.repo.heads["main"])


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


@pytest.fixture(scope="module")
def refused(tmp_path_factory: pytest.TempPathFactory) -> Attempt:
    """The tool land of a started Story whose Task is completed, under a gate of 25 lines."""
    return attempt(make_project(tmp_path_factory.mktemp("land")))


def test_the_refused_land_holds_the_last_lines_its_gate_printed(refused: Attempt) -> None:
    assert text(refused.reply).splitlines()[:-1] == LAST_LINES


def test_the_refused_land_ends_with_the_refusal_line(refused: Attempt) -> None:
    refusal = (
        "fgraph: error: S-0001 cannot land: development.gate = "
        f"{json.dumps(refused.gate)} exited with status 3"
    )
    assert text(refused.reply).splitlines()[-1] == refusal


def test_the_refused_land_is_a_tool_error(refused: Attempt) -> None:
    assert refused.reply.get("result", {}).get("isError") is True


def test_a_refused_land_merges_nothing_into_main(refused: Attempt) -> None:
    assert refused.after == refused.before
