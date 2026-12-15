"""The criterion of S-0314: a refused last commit answers the last lines its gate printed.

Run in process on the fake git of tests/functional/fake_git.py, with the real gate adapter of
src/flowgraph/development/gate.py: the gate of the record is a shell command that prints. The tool
commit of fgraph mcp answers its refusal as a tool error; the command line prints the gate as it
runs, then its refusal.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "Raise the commits of fgraph from 0 to 1"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "changed: work.txt", "--check", "test -f work.txt"),
]
LEAF = "S-0001-raise-the-commits-of"
MESSAGE = "feat: the work of T-0001"
COMMITTED = "committed T-0001 of S-0001 at {sha}\n"

# Gates of the record: a shell command line each, its output and its exit status.
MIXED = "echo gate out; echo gate err >&2; exit 3"
SILENT = "exit 1"
PASSING = "exit 0"
THOUSAND = "seq 1 1000; exit 1"
STDOUT_ONLY = "echo gate out; exit 3"

REFUSED = (
    "fgraph: error: T-0001 cannot commit: it is the last open Task of S-0001 and its gate "
    "development.gate = {gate} exited with status {status} -- nothing is committed"
)


@dataclass(frozen=True)
class Project:
    """A fake git repository holding a record whose gate is the one given, and its worktree."""

    repo: FakeGit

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
        """The configuration read, every check passing, the real gate and the fake git."""
        return {
            "open_git": self.repo.open_git,
            "load_config": read_config,
            "run_check": lambda command, directory: 0,
            "run_gate": run_gate,
        }


@dataclass(frozen=True)
class Attempt:
    """The reply of the tool commit, and the sha of HEAD in the worktree before and after it."""

    reply: dict[str, Any]
    before: str
    after: str


def make_project(parent: Path, gate: str) -> Project:
    """A repository whose development is on with the gate given, a Story with its Task planned."""
    made = Project(FakeGit(parent / "project"))
    (made.path / ".fgraph").mkdir()
    config = f"[development]\nenabled = true\ngate = {json.dumps(gate)}\n"
    (made.path / ".fgraph" / "config.toml").write_text(config, "utf-8")
    made.repo.commit_all(made.path, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK):
        outcome = fgraph_on_fake(argv, made.path, made.repo, **made.effects)
        assert outcome.status == 0
    return made


def head(project: Project) -> str:
    """The sha of HEAD in the worktree."""
    return project.repo.head(project.worktree).sha


def started(project: Project) -> Session:
    """A session of fgraph mcp on the project, with the Task started and its work written."""
    session = Session(project.path, **project.effects)
    tree = str(project.worktree)
    session.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
    session.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    session.call("start", directory=str(project.path), id="S-0001", agent="sonnet-a1")
    session.call("start", directory=tree, id="T-0001")
    (project.worktree / "work.txt").write_text("the work of T-0001\n", encoding="utf-8")
    return session


def attempt(project: Project) -> Attempt:
    """The tool commit of the Task, called once in the worktree, with the sha before and after."""
    session = started(project)
    before = head(project)
    reply = session.call("commit", directory=str(project.worktree), id="T-0001", message=MESSAGE)
    return Attempt(reply, before, head(project))


def text(reply: dict[str, Any]) -> str:
    """The text of the first content of the result of the reply; empty when there is none."""
    content = reply.get("result", {}).get("content") or [{}]
    return content[0].get("text", "")


@pytest.fixture(scope="module")
def refused(tmp_path_factory: pytest.TempPathFactory) -> Attempt:
    """The tool commit of a Task whose gate prints two lines and exits with 3."""
    return attempt(make_project(tmp_path_factory.mktemp("mixed"), MIXED))


@pytest.fixture(scope="module")
def thousand(tmp_path_factory: pytest.TempPathFactory) -> Attempt:
    """The tool commit of a Task whose gate prints a thousand lines and exits with 1."""
    return attempt(make_project(tmp_path_factory.mktemp("thousand"), THOUSAND))


@pytest.fixture(scope="module")
def silent(tmp_path_factory: pytest.TempPathFactory) -> Attempt:
    """The tool commit of a Task whose gate prints nothing and exits with 1."""
    return attempt(make_project(tmp_path_factory.mktemp("silent"), SILENT))


@pytest.fixture(scope="module")
def passing(tmp_path_factory: pytest.TempPathFactory) -> Attempt:
    """The tool commit of a Task whose gate exits with 0."""
    return attempt(make_project(tmp_path_factory.mktemp("passing"), PASSING))


@pytest.mark.xfail(strict=True)
def test_the_refused_commit_holds_the_lines_its_gate_printed(refused: Attempt) -> None:
    assert text(refused.reply).splitlines()[:2] == ["gate out", "gate err"]


@pytest.mark.xfail(strict=True)
def test_a_gate_of_a_thousand_lines_answers_its_last_lines_not_its_first(thousand: Attempt) -> None:
    assert text(thousand.reply).splitlines()[:1] == ["981"]


def test_the_refused_commit_ends_with_the_refusal_line(refused: Attempt) -> None:
    last = REFUSED.format(gate=json.dumps(MIXED), status=3)
    assert text(refused.reply).splitlines()[-1] == last


def test_the_refused_commit_is_a_tool_error(refused: Attempt) -> None:
    assert refused.reply.get("result", {}).get("isError") is True


def test_a_refused_commit_commits_nothing(refused: Attempt) -> None:
    assert refused.after == refused.before


def test_a_gate_that_prints_nothing_answers_the_refusal_alone(silent: Attempt) -> None:
    assert text(silent.reply) == REFUSED.format(gate=json.dumps(SILENT), status=1)


def test_a_passing_gate_answers_the_commit_line(passing: Attempt) -> None:
    assert text(passing.reply) == COMMITTED.format(sha=passing.after)


def test_the_command_line_prints_the_gate_before_its_refusal(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    project = make_project(tmp_path, STDOUT_ONLY)
    started(project)
    fgraph_on_fake(
        ["commit", "T-0001", f"--message={MESSAGE}"],
        project.worktree,
        project.repo,
        record=False,
        **project.effects,
    )
    assert capfd.readouterr().out == "gate out\n"
