"""The criterion of S-0336: fgraph release on a main that takes pull requests alone tags a commit
the remote main holds, the bump commit and the record brought there first by one pull request.

Run on the fake of the port of git and the fake tracker, with the real runner of the bump; no socket
is opened and no token of a tracker is read but the made-up one the test writes.
"""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.development.gate import run_gate
from tests.functional.command import NOW, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.test_release_bump import ADD_STORY, land, project
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

BUMP = "printf '%s\\n' {version} > VERSION"
KEY = f'[delivery]\npush = true\nmain = "pull-request"\nbump = "{BUMP}"\n'
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
PULLS = "https://dev.azure.com/org/Proj/_git/project/pullrequest"
SUBJECT = "chore(release): bump the version to 0.2.0"

# The three parts a test of a release reads: the repository, the tracker and what fgraph said.
Released = tuple[FakeGit, FakeTracker, Outcome]


class Clock:
    """The injected clock, moved on 20 s by each wait."""

    def __init__(self) -> None:
        self.at = NOW

    def now(self) -> datetime:
        return self.at

    def wait(self, seconds: float) -> None:
        self.at += timedelta(seconds=20)


def release(repo: FakeGit, tracker: FakeTracker, *argv: str) -> Outcome:
    """Run fgraph release with those flags on main, on the fakes."""
    clock = Clock()
    return fgraph_on_fake(
        ["release", *argv],
        repo.checkout,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_gate=run_gate,
        run_check=lambda command, directory: 0,
        now=clock.now,
        wait=clock.wait,
    )


def taking_pull_requests(tmp_path: Path, delivery: str = KEY) -> FakeGit:
    """A project tagged v0.1.0 with a Story landed and verified since, then main taking pull
    requests alone: a commit of the record its remote lacks, every push of main refused."""
    repo = project(tmp_path, f'[delivery]\nbump = "{BUMP}"\n')
    land(repo, ADD_STORY)
    config = repo.checkout / ".fgraph" / "config.toml"
    table = f"[development]\nenabled = true\n{delivery}{MAPPING}{token_line(tmp_path)}"
    config.write_text(table, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: main takes pull requests alone", ".fgraph/config.toml")
    repo.track("main")
    fgraph_on_fake(["add", "story", "Another", *CRITERION], repo.checkout, repo, record=False)
    repo.refused_pushes.add("main")
    return repo


def merging(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges each pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge"))


def bump_sha(repo: FakeGit) -> str:
    """The whole sha of the first commit whose subject is that of the bump to 0.2.0."""
    return next(c for c in repo.commits.values() if c.message.startswith(SUBJECT)).sha


class TestARelease:
    @pytest.fixture
    def released(self, tmp_path: Path) -> Released:
        repo = taking_pull_requests(tmp_path)
        tracker = merging(repo)
        return repo, tracker, release(repo, tracker, "--yes")

    def test_it_exits_with_zero(self, released: Released) -> None:
        assert released[2].status == 0

    def test_the_tag_pushed_names_a_commit_the_remote_main_holds(self, released: Released) -> None:
        repo = released[0]
        assert repo.holds_in(repo.remote().heads["main"], repo.remote().tags["v0.2.0"].sha)

    def test_the_tag_names_the_merge_of_the_record_pull_request(self, released: Released) -> None:
        repo = released[0]
        assert repo.tags["v0.2.0"].sha == repo.remote().heads["main"]

    def test_one_record_pull_request_carries_the_bump_and_the_record(
        self, released: Released
    ) -> None:
        assert len(released[1].asked) == 1

    def test_the_remote_main_holds_the_bump_commit(self, released: Released) -> None:
        repo = released[0]
        assert repo.holds_in(repo.remote().heads["main"], bump_sha(repo))

    def test_no_push_of_main_is_made(self, released: Released) -> None:
        assert ("main", "main") not in released[0].pushes

    def test_it_says_the_bump_the_carry_the_tag_and_its_push(self, released: Released) -> None:
        repo, _, outcome = released
        tagged = repo.tags["v0.2.0"].sha[:7]
        assert outcome.out == (
            f"bumped to 0.2.0 at {bump_sha(repo)[:7]}\n"
            f"carried 2 commits of the record to main by its record-pull-request {PULLS}/1"
            f" at {tagged}\ntagged v0.2.0 at {tagged}\npushed v0.2.0 to origin\n"
        )


class TestWithTheKeyLeftOut:
    @pytest.fixture
    def released(self, tmp_path: Path) -> Released:
        repo = taking_pull_requests(tmp_path, f'[delivery]\npush = true\nbump = "{BUMP}"\n')
        repo.refused_pushes.clear()
        tracker = FakeTracker()
        return repo, tracker, release(repo, tracker, "--yes")

    def test_a_release_pushes_main(self, released: Released) -> None:
        assert ("main", "main") in released[0].pushes

    def test_a_release_opens_no_pull_request(self, released: Released) -> None:
        assert released[1].asked == []

    def test_a_release_says_what_it_said_before(self, released: Released) -> None:
        repo, _, outcome = released
        tagged = repo.tags["v0.2.0"].sha[:7]
        assert outcome.out == (
            f"bumped to 0.2.0 at {tagged}\npushed main to origin\n"
            f"tagged v0.2.0 at {tagged}\npushed v0.2.0 to origin\n"
        )
