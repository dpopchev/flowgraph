"""The commit of a set over a hand-edited config file: a set commits the file whenever it differs.

The file is edited by hand and left uncommitted; a set of the value it already holds leaves its
bytes as they are, and the file must still be committed alone. Run end to end through `run` on the
fake of the port of git, tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CONFIG = ".fgraph/config.toml"
SET_BACKLOG = ["config", "set", "status.backlog", "10"]
REASON = "B-0056: a set that leaves a hand-edited file as it is makes no commit"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A main with a committed config file of backlog 5, then edited by hand to 10, uncommitted."""
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    (path / "README").write_text("a project\n", encoding="utf-8")
    (path / ".fgraph").mkdir()
    (path / CONFIG).write_text("[status]\nbacklog = 5\n", encoding="utf-8")
    repo.commit_all(path, "first")
    (path / CONFIG).write_text("[status]\nbacklog = 10\n", encoding="utf-8")
    fgraph_on_fake(SET_BACKLOG, path, repo)
    return repo


def test_the_history_holds_the_set_commit_over_first(repo: FakeGit) -> None:
    assert [message for _, message in reversed(repo.subjects("main"))] == [
        "fgraph: set status.backlog in the record",
        "first",
    ]


def test_nothing_is_left_uncommitted_after_the_set(repo: FakeGit) -> None:
    assert repo.uncommitted(repo.checkout) == []


def test_the_commit_holds_the_config_file_alone(repo: FakeGit) -> None:
    assert repo.changed_files(repo.head(repo.checkout).sha) == [CONFIG]
