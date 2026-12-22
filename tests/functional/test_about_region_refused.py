"""The criterion of S-0391, its refusal: a region that is no folder is refused at fgraph config set.

Run end to end on a record and a repository with a folder lib and the fake of the port of git,
tests/functional/fake_git.py; no git process is started.
"""

from pathlib import Path

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A record and a folder lib holding one module."""
    path = repo.checkout
    (path / "lib").mkdir(parents=True)
    (path / "lib" / "search.py").write_text("class Search: ...\n", encoding="utf-8")
    return path


def test_a_region_that_is_no_folder_is_refused_with_status_two_and_the_key_is_not_written(
    checkout: Path, repo: FakeGit
) -> None:
    refused = fgraph_on_fake(["config", "set", "about.regions", "lib, nowhere"], checkout, repo)
    written = checkout / ".fgraph" / CONFIG
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        'fgraph: error: about.regions is "lib, nowhere": nowhere is no folder of the repository'
        " root",
    )
    assert not written.exists() or "nowhere" not in written.read_text(encoding="utf-8")
