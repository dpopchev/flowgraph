"""The criterion of S-0191: a start or a hand past `[limits]` is refused, naming the limit.

Under `limits.started` a start past as many started work items is refused, and under
`limits.agent` a start with --agent or a hand to an agent that holds as many is refused. Run end
to end through `run` on a real git repository in a temporary directory, never a faked git; the
identity of its commits comes from the environment and no git config is read.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLES = ("Raise the Stories fgraph lists from 0 to 1", "another title", "a third title")
STATE_LIMIT = "[limits]\nstarted = 1\n"
AGENT_LIMIT = "[development]\nenabled = true\n[limits]\nagent = 1\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0191: fgraph holds no limit per state or per holder"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: NOW,
            open_git=open_git,
            load_config=read_config,
            run_check=lambda command, directory: 0,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def make_repository(path: Path, config: str, checked: bool) -> Path:
    """A git repository on main whose first commit holds the config, three Stories, a Task each.

    A Task is added with a check when the development is on, with none when it is off.
    """
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "chore: set the limits")
    check = ["--check", "make test"] if checked else []
    for number, title in enumerate(TITLES, start=1):
        fgraph(["add", "story", title, *CRITERION], path)
        task = ["add", "task", "a task title", "--parent", f"S-{number:04d}"]
        fgraph([*task, "--output", f"T-{number:04d}.txt", *check], path)
    return path


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def by_state(tmp_path: Path) -> Path:
    """The checkout under limits.started = 1, the development off, with S-0001 started."""
    path = make_repository(tmp_path / "project", STATE_LIMIT, checked=False)
    fgraph(["start", "S-0001"], path)
    return path


@pytest.fixture
def by_agent(tmp_path: Path) -> Path:
    """The checkout under limits.agent = 1: S-0001 held by sonnet-a1, S-0002 by haiku-b1."""
    path = make_repository(tmp_path / "project", AGENT_LIMIT, checked=True)
    runs(path, ["start", "S-0001", "--agent", "sonnet-a1"])
    runs(path, ["start", "S-0002", "--agent", "haiku-b1"])
    return path


@pytest.fixture
def second(tmp_path: Path, by_agent: Path) -> Path:
    """The worktree of S-0002, where its branch is checked out."""
    return tmp_path / "project.worktrees" / "S-0002-another-title"


class TestAStartPastLimitsStartedOne:
    @pytest.fixture
    def refused(self, by_state: Path) -> Outcome:
        return fgraph(["start", "S-0002"], by_state)

    @XFAIL
    def test_a_start_past_the_limit_of_the_state_exits_with_two_naming_the_limit_and_its_work_item(
        self, refused: Outcome
    ) -> None:
        expected = "fgraph: error: S-0002 cannot start: limits.started = 1, started already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [expected])

    @XFAIL
    def test_nothing_is_written_by_the_start_refused(
        self, refused: Outcome, by_state: Path
    ) -> None:
        assert (
            git(by_state, "status", "--porcelain"),
            git(by_state, "log", "-1", "--format=%s", "main"),
        ) == ("", "chore: start S-0001 in the record")


class TestAStartAndAHandPastLimitsAgentOne:
    @XFAIL
    def test_a_start_to_an_agent_at_its_limit_exits_with_two_naming_the_limit_and_its_work_item(
        self, by_agent: Path
    ) -> None:
        refused = fgraph(["start", "S-0003", "--agent", "sonnet-a1"], by_agent)
        held = "S-0003 cannot be handed to sonnet-a1: limits.agent = 1, held already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {held}"])

    @XFAIL
    def test_no_branch_is_made_by_the_start_refused(self, by_agent: Path) -> None:
        fgraph(["start", "S-0003", "--agent", "sonnet-a1"], by_agent)
        branches = git(by_agent, "branch", "--list", "--format=%(refname:short)", "wi/*")
        assert branches.splitlines() == [
            "wi/S-0001-raise-the-stories-fgraph",
            "wi/S-0002-another-title",
        ]

    @XFAIL
    def test_a_hand_to_an_agent_at_its_limit_exits_with_two_naming_the_limit_and_its_work_item(
        self, second: Path
    ) -> None:
        refused = fgraph(["hand", "S-0002", "--agent", "sonnet-a1"], second)
        held = "S-0002 cannot be handed to sonnet-a1: limits.agent = 1, held already: S-0001"
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [f"fgraph: error: {held}"])

    @XFAIL
    def test_nothing_is_written_by_the_hand_refused(self, second: Path) -> None:
        fgraph(["hand", "S-0002", "--agent", "sonnet-a1"], second)
        assert (git(second, "status", "--porcelain"), git(second, "log", "-1", "--format=%s")) == (
            "",
            "chore: start S-0002 in the record",
        )
