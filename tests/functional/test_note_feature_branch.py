"""The note of a Feature with the development on: written on main alone, as one commit.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists", *CRITERION, "--parent", "F-0001"]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
NOTE = ["note", "F-0001", "--finding", "the budget is not agreed"]
LEAF = "S-0001-raise-the-stories-fgraph"
FEATURE_FILE = ".fgraph/items/F-0001.toml"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main of a repository with the development on, S-0001 of F-0001 started."""
    path = repo.checkout
    record = path / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(path, "chore: turn the development on")
    for argv in (ADD_FEATURE, ADD_STORY, ADD_TASK, ["start", "F-0001"]):
        fgraph(argv, path, repo)
    return path


def test_the_note_of_a_feature_on_main_is_one_commit_with_its_file_alone(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(NOTE, checkout, repo)
    assert (
        repo.head(checkout).message,
        "\n".join(repo.changed_files(repo.head(checkout).sha) or []),
    ) == ("fgraph: note F-0001 in the record", FEATURE_FILE)


def test_the_note_of_a_feature_on_the_branch_of_its_story_is_refused(
    checkout: Path, tmp_path: Path, repo: FakeGit
) -> None:
    refused = fgraph(NOTE, tmp_path / "project.worktrees" / LEAF, repo)
    alone = f"the branch wi/{LEAF} writes S-0001 alone"
    assert (refused.status, refused.err.splitlines()[-1:]) == (
        2,
        [f"fgraph: error: F-0001 is not written here: {alone}"],
    )
