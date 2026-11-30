"""The expected of B-0038: no git identity gives one line of fgraph and writes nothing.

Run end to end through `run` on the real git in a temporary directory, never a faked git. The
environment holds no identity and no git config of the machine is read: git is told to use only
the config it is given, so the test is the same on every machine.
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
LINE = "fgraph: error: git has no identity to commit with: set user.name and user.email"
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0038: a refusal for no git identity ends in the lines of git"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on its files and the real git, making the record through make_dir."""
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=open_git,
        now=lambda: NOW,
        load_config=read_config,
        make_dir=Path.mkdir,
        remove_dir=Path.rmdir,
    )
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No identity in the environment, and a git config that gives none and guesses none."""
    for name in (
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
        "EMAIL",
    ):
        monkeypatch.delenv(name, raising=False)
    config = tmp_path / "gitconfig"
    config.write_text("[user]\n\tuseConfigOnly = true\n", encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with no commit, since no commit can be made without an identity."""
    path = tmp_path / "project"
    path.mkdir()
    subprocess.run(
        ["git", "init", "--quiet", "--initial-branch", "main"],
        cwd=path,
        check=True,
        capture_output=True,
    )
    return path


class TestAnInitWithoutIdentity:
    @pytest.fixture
    def refused(self, checkout: Path) -> Outcome:
        return fgraph(["init"], checkout)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_dot_directory_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph").exists()

    @XFAIL
    def test_ends_its_error_with_the_one_line_of_fgraph(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[1:] == [LINE]


class TestAnAddWithoutIdentity:
    @pytest.fixture
    def refused(self, checkout: Path) -> Outcome:
        (checkout / ".fgraph").mkdir()
        return fgraph(
            [
                "add",
                "story",
                "a title",
                "--given",
                "a state",
                "--when",
                "an action",
                "--then",
                "another",
            ],
            checkout,
        )

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_item_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph" / "items" / "S-0001.toml").exists()

    @XFAIL
    def test_ends_its_error_with_the_one_line_of_fgraph(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[1:] == [LINE]
