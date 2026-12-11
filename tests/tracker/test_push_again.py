"""A second fgraph tracker push sends nothing: every item that has an external name is skipped."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def first() -> FakeTracker:
    """The tracker the record is pushed to the first time, which holds what that push made."""
    return FakeTracker()


@pytest.fixture
def repo(tmp_path: Path, first: FakeTracker) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, pushed once."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    run(PUSH, made, first)
    return made


def test_a_second_run_creates_no_counterpart(repo: FakeGit) -> None:
    again = FakeTracker()
    run(PUSH, repo, again)
    assert again.created == []


def test_a_second_run_prints_nothing_and_exits_0(repo: FakeGit) -> None:
    assert run(PUSH, repo, FakeTracker()) == Outcome(0, "", "")


def test_a_second_run_makes_no_commit(repo: FakeGit) -> None:
    before = repo.subjects("main")
    run(PUSH, repo, FakeTracker())
    assert repo.subjects("main") == before


def test_a_second_run_changes_no_file(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    assert repo.uncommitted(repo.checkout) == []


def test_a_work_item_added_later_is_created_under_the_name_its_feature_holds(
    repo: FakeGit,
) -> None:
    run(["add", "story", "Another", "--parent", "F-0001", *CRITERION], repo, FakeTracker())
    again = FakeTracker()
    run(PUSH, repo, again)
    assert [(each.title, each.parent) for each in again.created] == [("Another", "AB#1")]


def test_a_second_run_sends_the_tracker_no_write(repo: FakeGit, first: FakeTracker) -> None:
    before = list(first.stepped)
    run(PUSH, repo, first)
    assert first.stepped == before
