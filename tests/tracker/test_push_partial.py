"""A push the tracker fails midway keeps and commits the names it got, so none is made twice."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Counterpart, ExternalName, TrackerError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
ITEMS = ".fgraph/items"
FAILURE = "POST https://dev.azure.com/org/P/_apis/wit/workitems/$Issue returned 503"


@dataclass
class FailingTracker(FakeTracker):
    """A tracker that creates two counterparts, then fails on the third."""

    def create(self, counterpart: Counterpart) -> ExternalName:
        """Keep the counterpart as the fake does, but raise TrackerError on the third."""
        if len(self.created) == 2:
            raise TrackerError(FAILURE)
        return super().create(counterpart)


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, the mapping committed."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    return made


def test_a_push_the_tracker_fails_exits_2(repo: FakeGit) -> None:
    assert run(PUSH, repo, FailingTracker()).status == 2


def test_a_push_the_tracker_fails_names_the_failure(repo: FakeGit) -> None:
    assert FAILURE in run(PUSH, repo, FailingTracker()).err


def test_the_names_got_before_the_failure_are_committed(repo: FakeGit) -> None:
    run(PUSH, repo, FailingTracker())
    head = repo.subjects("main")[-1][0]
    assert sorted(repo.files_of(head) or []) == [
        f"{ITEMS}/B-0001.toml",
        f"{ITEMS}/F-0001.toml",
        ".fgraph/tracker-last.toml",
    ]


def test_the_file_of_an_item_created_before_the_failure_holds_its_name(repo: FakeGit) -> None:
    run(PUSH, repo, FailingTracker())
    held = (repo.checkout / ITEMS / "F-0001.toml").read_text(encoding="utf-8")
    assert 'external_name = "AB#1"' in held


def test_the_next_run_creates_only_the_item_left_under_the_name_of_its_feature(
    repo: FakeGit,
) -> None:
    run(PUSH, repo, FailingTracker())
    again = FakeTracker()
    run(PUSH, repo, again)
    assert [(each.title, each.parent) for each in again.created] == [("A story", "AB#1")]
