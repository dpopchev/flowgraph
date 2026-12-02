"""The criterion of S-0205: fgraph status names no line that a start refuses for limits.started.

The record turns the development on with `parallel = 3`, sets `limits.started` as each class
says, and holds S-0001 started with S-0002 and S-0003 in Backlog, each with a Task. Run end to
end through `run` on a real git repository in a temporary directory, never a faked git; the
identity of its commits comes from the environment and no git config is read.
"""

import json
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLES = ("title 1", "title 2", "title 3")
ONE_STARTED = "[development]\nenabled = true\nparallel = 3\n[limits]\nstarted = 1\n"
TWO_STARTED = "[development]\nenabled = true\nparallel = 3\n[limits]\nstarted = 2\n"
# With development.enabled true main never holds a started work item blocked: this one is off.
BLOCKED_ONE_STARTED ="[development]\nenabled = false\nparallel = 3\n[limits]\nstarted = 1\n"
REFUSAL = "fgraph: error: S-0002 cannot start: limits.started = 1, started already: S-0001"
XFAIL = pytest.mark.xfail(strict=True, reason="S-0205: status names a start limits.started refuses")
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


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
    )
    return Outcome(status, "".join(out), "".join(err))


def arrange(argv: Sequence[str], cwd: Path) -> None:
    """Run the command of an arrangement in cwd; raises with it and its stderr on failure."""
    done = fgraph(argv, cwd)
    if done.status != 0:
        raise RuntimeError(f"fgraph {' '.join(argv)} exited {done.status}: {done.err}")


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def make_checkout(path: Path, config: str) -> Path:
    """A git repository on main under the config: S-0001 started, S-0002 and S-0003 in Backlog.

    A Task is added with a check when the development is on, with none when it is off.
    """
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(config, encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "chore: set the limits")
    check = ["--check", "make test"] if "enabled = true" in config else []
    for number, title in enumerate(TITLES, start=1):
        arrange(["add", "story", title, *CRITERION], path)
        task = ["add", "task", "a task title", "--parent", f"S-{number:04d}"]
        arrange([*task, "--output", "an output", *check], path)
    arrange(["start", "S-0001"], path)
    return path


def can_start(path: Path) -> list[str]:
    """The ids fgraph status --format json names as able to start."""
    document: dict[str, Any] = json.loads(fgraph(["status", "--format", "json"], path).out)
    return document["can_start"]


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class TestStatusWithLimitsStartedOneAndOneStarted:
    @pytest.fixture
    def checkout(self, tmp_path: Path) -> Path:
        return make_checkout(tmp_path / "project", ONE_STARTED)

    @XFAIL
    def test_can_start_is_empty(self, checkout: Path) -> None:
        assert can_start(checkout) == []

    @XFAIL
    def test_next_to_start_is_none(self, checkout: Path) -> None:
        document = json.loads(fgraph(["status", "--format", "json"], checkout).out)
        assert document["next_to_start"] is None

    @XFAIL
    def test_the_text_counts_nothing_as_able_to_start(self, checkout: Path) -> None:
        printed = fgraph(["status"], checkout).out
        assert "can start" not in printed

    def test_start_with_no_id_exits_with_two_naming_the_limit(self, checkout: Path) -> None:
        refused = fgraph(["start"], checkout)
        assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL])


class TestStatusWithLimitsStartedTwoAndOneStarted:
    @pytest.fixture
    def checkout(self, tmp_path: Path) -> Path:
        return make_checkout(tmp_path / "project", TWO_STARTED)

    @XFAIL
    def test_can_start_lists_one_id(self, checkout: Path) -> None:
        assert can_start(checkout) == ["S-0002"]


class TestStatusWithALimitsStartedOneAndABlockedStart:
    @pytest.fixture
    def checkout(self, tmp_path: Path) -> Path:
        path = make_checkout(tmp_path / "project", BLOCKED_ONE_STARTED)
        arrange(["block", "S-0001", "--reason", "a reason", "--waiting-on", "developer"], path)
        return path

    @XFAIL
    def test_can_start_lists_one_id(self, checkout: Path) -> None:
        assert can_start(checkout) == ["S-0002"]
