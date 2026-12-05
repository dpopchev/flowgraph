"""The expected of S-0209: fgraph goal takes several Feature ids and prints the one line.

Run end to end through `run` on a real git repository in a temporary directory; the identity of
its commits comes from the environment and no git config is read.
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
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
DRIVEN_BY_AN_AGENT = '[development]\nenabled = true\ndriver = "agent"\n'
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
LINE_START = (
    "/goal Develop F-0001 and F-0002 until fgraph show F-0001 lists S-0001 completed and "
    "fgraph show F-0002 lists S-0002 completed, or stop after 8 hours."
)


def story(title: str, parent: str) -> list[str]:
    return ["add", "story", title, *CRITERION, "--parent", parent, "--complexity", "low"]


def task(parent: str) -> list[str]:
    return [
        "add",
        "task",
        "a task title",
        "--parent",
        parent,
        "--output",
        "an output",
        "--check",
        "make test",
    ]


@dataclass(frozen=True)
class Outcome:
    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on its `.fgraph/` files and the real git."""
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


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Driven by an agent: F-0001 holds S-0001 and F-0002 holds S-0002, each planned."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph").mkdir()
    (path / ".fgraph" / "config.toml").write_text(DRIVEN_BY_AN_AGENT, encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "chore: turn the development on")
    commands = [
        FEATURE,
        FEATURE,
        story("title 1", "F-0001"),
        story("title 2", "F-0002"),
        task("S-0001"),
        task("S-0002"),
    ]
    for argv in commands:
        made = fgraph(argv, path)
        assert made.status == 0, f"{' '.join(argv)}: {made.err}"
    return path


def test_two_features_print_one_line_naming_both(checkout: Path) -> None:
    printed = fgraph(["goal", "F-0001", "F-0002"], checkout)
    assert (printed.status, printed.out.startswith(LINE_START)) == (0, True)


def test_one_id_named_twice_is_refused_with_two(checkout: Path) -> None:
    refused = fgraph(["goal", "F-0001", "F-0001"], checkout)
    assert (refused.status, refused.out) == (2, "")


def test_one_id_named_twice_is_refused_naming_it(checkout: Path) -> None:
    refused = fgraph(["goal", "F-0001", "F-0002", "F-0001"], checkout)
    assert "F-0001" in refused.err.splitlines()[-1]
