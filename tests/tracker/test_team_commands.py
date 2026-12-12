"""Drift reads the counterparts under the area of the team where tracker.area is unset."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Seen
from flowgraph.tracker.port_team import TeamDefaults
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import (
    ADD_STORY,
    ADD_TASK,
    DEVELOPMENT,
    LAND,
    OPENED,
    PULL,
    WORKTREE,
)
from tests.tracker.landing import fgraph as fgraph_landing
from tests.tracker.pushed import AT, CRITERION, MAPPING, SETUP, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
DRIFT = ["tracker", "drift"]
AREA = 'area = "Proj"\n'
ITERATION = 'iteration = "Proj\\\\Sprint 1"\n'
TEAM = 'team = "my team"\n'
GIVEN = TeamDefaults("Proj\\Team Area", "Proj\\Team Sprint")
SECOND = (
    ["add", "story", "Second", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "Another task", "--parent", "S-0002", "--output", "a file"],
)
WHEN = "2026-12-11T10:00:00Z"


def run(argv: list[str], repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in the checkout of the fake git, the fake tracker given."""
    return fgraph_on_fake(
        argv, repo.checkout, repo, AT, load_config=read_config, open_tracker=tracker.open
    )


def seen(name: str, title: str, state: str) -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, "", "Proj", "Ada", WHEN)


IN_STEP = (
    seen("AB#1", "A feature", "Doing"),
    seen("AB#2", "A bug", "Removed"),
    seen("AB#3", "A story", "Doing"),
)


def team_only(repo: FakeGit, extra: str = TEAM) -> None:
    """Rewrite the tracker table with the area and the iteration unset, and the extra lines."""
    mapping = MAPPING.replace(AREA, "").replace(ITERATION, "") + extra
    (repo.checkout / ".fgraph" / "config.toml").write_text(
        mapping + token_line(repo.checkout), encoding="utf-8"
    )
    repo.commit_all(repo.checkout, "chore: the team alone")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A record with a Feature, a started Story and a removed Bug, pushed once."""
    made = FakeGit(tmp_path / "project")
    for argv in SETUP:
        run(argv, made, FakeTracker())
    (made.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(made.checkout), encoding="utf-8"
    )
    made.commit_all(made.checkout, "chore: map the tracker")
    run(PUSH, made, FakeTracker())
    return made


def test_drift_reads_the_counterparts_under_the_area_of_the_team(repo: FakeGit) -> None:
    team_only(repo)
    held = FakeTracker(gives=GIVEN, seen=IN_STEP)
    out = run(DRIFT, repo, held)
    assert (out.status, held.areas, held.read) == (0, ["Proj\\Team Area"], ["my team"])


def test_a_team_giving_no_area_refuses_drift_naming_the_key_and_the_team(repo: FakeGit) -> None:
    team_only(repo)
    held = FakeTracker(gives=TeamDefaults(None, "Proj\\Team Sprint"), seen=IN_STEP)
    out = run(DRIFT, repo, held)
    assert (out.status, "tracker.area" in out.err, "my team" in out.err, held.areas) == (
        2,
        True,
        True,
        [],
    )


def test_pull_reads_the_counterparts_under_the_area_of_the_team(repo: FakeGit) -> None:
    team_only(repo)
    held = FakeTracker(gives=GIVEN, seen=IN_STEP)
    out = run(["tracker", "pull"], repo, held)
    assert (out.status, held.areas, held.read) == (0, ["Proj\\Team Area"], ["my team"])


def test_a_move_steps_its_counterpart_with_the_area_unset(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    for argv in (*SETUP, *SECOND):
        run(argv, repo, FakeTracker())
    (repo.checkout / ".fgraph" / "config.toml").write_text(
        MAPPING + token_line(repo.checkout), encoding="utf-8"
    )
    repo.commit_all(repo.checkout, "chore: map the tracker")
    held = FakeTracker(gives=GIVEN)
    run(PUSH, repo, held)
    team_only(repo)
    held.read.clear()
    done = run(["start", "S-0002"], repo, held)
    assert (done.err, held.stepped[-1].state, held.read) == ("", "Doing", [])


def test_a_landing_opens_its_pull_request_with_the_area_unset(tmp_path: Path) -> None:
    repo, tracker = FakeGit(tmp_path / "project"), FakeTracker(gives=GIVEN)
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    mapping = MAPPING.replace(AREA, "").replace(ITERATION, "") + TEAM
    config.write_text(f"{DEVELOPMENT}{PULL}{mapping}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: map the tracker")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], PUSH):
        fgraph_landing(argv, checkout, repo, tracker)
    worktree = tmp_path / WORKTREE
    fgraph_landing(["start", "T-0001"], worktree, repo, tracker)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph_landing(["complete", "T-0001", "--commit", done], worktree, repo, tracker)
    repo.track("main")
    tracker.read.clear()
    assert (fgraph_landing(LAND, checkout, repo, tracker).out, tracker.read) == (OPENED, [])
