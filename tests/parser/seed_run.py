"""The run of fgraph a seed test drives: entry.main in process, on real files and real git."""

import contextlib
import io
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


def ran(argv: list[str], cwd: Path) -> Outcome:
    """Run `fgraph` with the arguments in cwd through entry.main, and take what it wrote."""
    out, err = io.StringIO(), io.StringIO()
    status = 0
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        patch.chdir(cwd)
        patch.setattr(sys, "argv", ["fgraph", *argv])
        try:
            main()
        except SystemExit as ended:
            status = ended.code if isinstance(ended.code, int) else 2
    return Outcome(status, out.getvalue(), err.getvalue())


def seeded_in(tmp_path_factory: pytest.TempPathFactory, *options: str) -> tuple[Path, Outcome]:
    """Seed a new directory under a fresh root with git left no identity; where and what it said."""
    root = tmp_path_factory.mktemp("seed")
    with pytest.MonkeyPatch.context() as patch:
        no_identity(patch, root)
        target = root / "seeded"
        return target, ran(["seed", str(target), *options], root)
