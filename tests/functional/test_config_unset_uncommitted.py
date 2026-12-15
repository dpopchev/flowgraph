"""The commit of an unset of an absent key over a hand-edited config file: it commits the file.

The file is edited by hand and left uncommitted; an unset of a key the file does not hold leaves
its bytes as the store writes them, and the file must still be committed alone. Run end to end
through `run` on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1).
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CONFIG = ".fgraph/config.toml"
SET_BACKLOG = ["config", "set", "status.backlog", "5"]
UNSET_GATE = ["config", "unset", "development.gate"]
REASON = "B-0194: an unset of an absent key over a hand-edited file makes no commit"


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A main whose committed config file, in the form of the store, is edited by hand to 10."""
    seed = FakeGit(tmp_path / "seed")
    seed_path = seed.checkout
    (seed_path / "README").write_text("a project\n", encoding="utf-8")
    (seed_path / ".fgraph").mkdir()
    seed.commit_all(seed_path, "seed")
    fgraph_on_fake(SET_BACKLOG, seed_path, seed)
    stored = (seed_path / CONFIG).read_text(encoding="utf-8")
    repo = FakeGit(tmp_path / "project")
    path = repo.checkout
    (path / "README").write_text("a project\n", encoding="utf-8")
    (path / ".fgraph").mkdir()
    (path / CONFIG).write_text(stored, encoding="utf-8")
    repo.commit_all(path, "first")
    (path / CONFIG).write_text(stored.replace("backlog = 5", "backlog = 10"), encoding="utf-8")
    fgraph_on_fake(UNSET_GATE, path, repo)
    return repo


@pytest.mark.xfail(strict=True, reason=REASON)
def test_the_history_holds_the_unset_commit_over_first(repo: FakeGit) -> None:
    assert [message for _, message in reversed(repo.subjects("main"))] == [
        "fgraph: unset development.gate in the record",
        "first",
    ]


@pytest.mark.xfail(strict=True, reason=REASON)
def test_nothing_is_left_uncommitted_after_the_unset(repo: FakeGit) -> None:
    assert repo.uncommitted(repo.checkout) == []


@pytest.mark.xfail(strict=True, reason=REASON)
def test_the_commit_holds_the_config_file_alone(repo: FakeGit) -> None:
    assert repo.changed_files(repo.head(repo.checkout).sha) == [CONFIG]
