"""The run of fgraph a seed test drives: entry.main in process, on real files and real git."""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.entry import main

IDENTITY = (
    "GIT_AUTHOR_NAME",
    "GIT_AUTHOR_EMAIL",
    "GIT_COMMITTER_NAME",
    "GIT_COMMITTER_EMAIL",
)


@dataclass(frozen=True)
class Outcome:
    """What one run of fgraph left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def no_identity(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Leave git no identity: none in the environment, an empty global config, no system one."""
    for name in IDENTITY:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def fgraph(
    argv: list[str],
    cwd: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Outcome:
    """Run `fgraph` with the arguments in cwd through entry.main, and take what it wrote."""
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(sys, "argv", ["fgraph", *argv])
    status = 0
    try:
        main()
    except SystemExit as ended:
        status = ended.code if isinstance(ended.code, int) else 2
    captured = capsys.readouterr()
    return Outcome(status, captured.out, captured.err)


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, less its last newline; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.removesuffix("\n")
