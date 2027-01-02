"""fgraph remove of an item whose external name is no counterpart of the tracker prints its line
and a warning for that item alone, with no traceback, and steps no counterpart of it."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

WRONG = "Some title with spaces"
WARN = (
    f'[WARN] S-0002: external name "{WRONG}" is no counterpart of azure-devops, '
    "which takes AB# and a number, so its counterpart is not stepped"
)
ADD_WRONG = [
    "add",
    "story",
    WRONG,
    "--parent",
    "F-0001",
    "--realizes",
    "1",
    *CRITERION,
    "--external-name",
    WRONG,
]
ADD_NAMED = [
    "add",
    "story",
    "Sibling",
    "--parent",
    "F-0001",
    "--realizes",
    "1",
    *CRITERION,
    "--external-name",
    "AB#7",
]
REMOVE_WRONG = ["remove", "S-0002", "--reason", "x"]
REMOVE_SIBLING = ["remove", "S-0003", "--reason", "x"]


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a started Feature, a Story holding a wrong name, a Story holding AB#7, and
    the tracker named after both were added."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    run(ADD_WRONG, made, FakeTracker())
    run(ADD_NAMED, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def test_a_remove_of_a_wrong_name_exits_0(repo: FakeGit) -> None:
    assert run(REMOVE_WRONG, repo, FakeTracker()).status == 0


def test_a_remove_of_a_wrong_name_prints_the_removal(repo: FakeGit) -> None:
    assert run(REMOVE_WRONG, repo, FakeTracker()).out.startswith("removed S-0002")


def test_a_remove_of_a_wrong_name_prints_the_warning_for_its_item(repo: FakeGit) -> None:
    assert WARN in run(REMOVE_WRONG, repo, FakeTracker()).err.splitlines()


def test_a_remove_of_a_wrong_name_prints_no_traceback(repo: FakeGit) -> None:
    assert "Traceback" not in run(REMOVE_WRONG, repo, FakeTracker()).err


def test_a_remove_of_a_wrong_name_opens_no_tracker(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(REMOVE_WRONG, repo, tracker)
    assert tracker.opened == []


def test_a_remove_of_a_sibling_steps_its_counterpart(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(REMOVE_SIBLING, repo, tracker)
    assert [each.name for each in tracker.stepped] == ["AB#7"]


def test_a_remove_of_a_sibling_prints_no_warning_for_the_wrong_name(repo: FakeGit) -> None:
    assert "[WARN]" not in run(REMOVE_SIBLING, repo, FakeTracker()).err
