"""The criterion of S-0406: `fgraph init` ends with one line that names `fgraph delivery`.

Run end to end through `run` in tmp_path, on a real git repository for the line of the gitignore,
its identity from the environment and no git config of the machine read.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, fgraph, fgraph_on_git

pytestmark = pytest.mark.functional

MAKING: Effects = {"make_dir": Path.mkdir, "remove_dir": Path.rmdir, "load_config": read_config}

LAST = "fgraph delivery prints what each command of the record runs"


def test_outside_git_the_line_follows_the_record(tmp_path: Path) -> None:
    outcome = fgraph(["init"], tmp_path, record=False, **MAKING)
    assert outcome.out.splitlines() == [f"record: {tmp_path / '.fgraph'}", LAST]


def test_the_last_line_says_each_command(tmp_path: Path) -> None:
    outcome = fgraph(["init"], tmp_path, record=False, **MAKING)
    last = "fgraph delivery prints what each command of the record runs"
    assert outcome.out.splitlines()[-1] == last
    assert "move" not in outcome.out


@pytest.mark.integration
def test_in_git_the_line_follows_the_line_of_the_gitignore(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "a")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "a@a")
    checkout = tmp_path / "project"
    checkout.mkdir()
    subprocess.run(["git", "init", "--quiet", "--initial-branch", "main"], cwd=checkout, check=True)
    outcome = fgraph_on_git(["init"], checkout, record=False, **MAKING)
    assert outcome.out.splitlines() == [
        f"record: {checkout / '.fgraph'}",
        f"gitignore: added /local/ to {checkout / '.gitignore'}",
        LAST,
    ]
