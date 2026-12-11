"""fgraph tracker push keeps the external name of each counterpart it creates, in one commit."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
ITEMS = ".fgraph/items"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, the mapping committed."""
    made = FakeGit(tmp_path / "project")
    tracker = FakeTracker()
    for argv in SETUP:
        run(argv, made, tracker)
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def test_show_of_a_work_item_prints_the_name_the_tracker_gave_it(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(PUSH, repo, tracker)
    assert "  external name AB#3\n" in run(["show", "S-0001"], repo, tracker).out


def test_show_of_a_feature_prints_the_name_the_tracker_gave_it(repo: FakeGit) -> None:
    tracker = FakeTracker()
    run(PUSH, repo, tracker)
    assert "  external name AB#1\n" in run(["show", "F-0001"], repo, tracker).out


def test_the_file_of_a_removed_item_holds_its_external_name(repo: FakeGit) -> None:
    run(PUSH, repo, FakeTracker())
    held = (repo.checkout / ITEMS / "B-0001.toml").read_text(encoding="utf-8")
    assert 'external_name = "AB#2"' in held


def test_the_push_is_one_commit_of_the_files_it_named(repo: FakeGit) -> None:
    before = len(repo.subjects("main"))
    run(PUSH, repo, FakeTracker())
    head = repo.subjects("main")[-1][0]
    assert (len(repo.subjects("main")) - before, sorted(repo.files_of(head) or [])) == (
        1,
        [
            f"{ITEMS}/B-0001.toml",
            f"{ITEMS}/F-0001.toml",
            f"{ITEMS}/S-0001.toml",
            ".fgraph/tracker-last.toml",
        ],
    )
