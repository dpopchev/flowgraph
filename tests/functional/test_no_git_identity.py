"""The expected of B-0038: no git identity gives one line of fgraph and writes nothing.

Run end to end through `run` on the real git in a temporary directory, never a faked git. The
environment holds no identity and no git config of the machine is read: git is told to use only
the config it is given, so the test is the same on every machine.
"""

import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

MAKING: Effects = {"make_dir": Path.mkdir, "remove_dir": Path.rmdir}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
LINE = "fgraph: error: git has no identity to commit with: set user.name and user.email"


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
        return fgraph(["init"], checkout, record=False, **MAKING)

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_dot_directory_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph").exists()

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
            record=False,
            **MAKING,
        )

    def test_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_leaves_no_item_behind(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / ".fgraph" / "items" / "S-0001.toml").exists()

    def test_ends_its_error_with_the_one_line_of_fgraph(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[1:] == [LINE]
