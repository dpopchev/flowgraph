"""The criterion of S-0324, the moves: the counterpart of a Risk takes the state the mapping gives
the bucket of the Risk, in each state it can be in, and a Risk lands through a pull request once it
has one. Run on the fake of git and the fake tracker, no process and no socket."""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, MAPPING, FakeTracker, token_line
from tests.tracker.risk_pushed import RISK_KEYS

pytestmark = pytest.mark.command

# The tests that fail until a Risk has a counterpart; the Task that gives it takes the mark off.
COUNTERPART = pytest.mark.xfail(strict=True, reason="S-0324: a Risk has no counterpart yet")
# The test that fails until the keys of the Risk exist: a config that names them is refused.
KEYS = pytest.mark.xfail(strict=True, reason="S-0324: the keys of the Risk are not added yet")
PUSH = ["tracker", "push"]
RISK = ["add", "risk", "The cache goes stale", "--trigger", "t", "--impact", "i"]
TASK = [*("add", "task", "a task", "--parent", "R-0001", "--output", "work.txt", "--check", "make")]
BRANCH = "wi/R-0001-the-cache-goes-stale"
WORKTREE = "R-0001-the-cache-goes-stale"
DEVELOPMENT = "[development]\nenabled = true\n"
PULL = 'merge = "pull-request"\napprover = "developer"\n'


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git and the fake tracker, every check passing."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
    )


def mapped(tmp_path: Path, merge: str = "") -> tuple[FakeGit, FakeTracker]:
    """The checkout of main, the development on with the merge given, the tracker mapped."""
    repo, tracker = FakeGit(tmp_path / "project"), FakeTracker()
    record = repo.checkout / ".fgraph"
    record.mkdir()
    config = DEVELOPMENT + merge + MAPPING + RISK_KEYS + token_line(tmp_path)
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: map the tracker")
    return repo, tracker


def held(tracker: FakeTracker, name: str = "AB#1") -> tuple[str, frozenset[str]]:
    """The state and the tags the fake tracker holds of the counterpart."""
    return tracker.held[name]


@pytest.fixture
def risk(tmp_path: Path) -> tuple[FakeGit, FakeTracker]:
    """A Risk with a Task in Backlog, pushed as AB#1."""
    repo, tracker = mapped(tmp_path)
    for argv in ([*RISK, "--complexity", "low"], TASK, PUSH):
        assert run(argv, repo.checkout, repo, tracker).status == 0
    return repo, tracker


@COUNTERPART
def test_the_counterpart_of_a_risk_in_backlog_is_to_do(risk: tuple[FakeGit, FakeTracker]) -> None:
    assert held(risk[1]) == ("To Do", frozenset({"risk"}))


@COUNTERPART
def test_the_start_block_unblock_and_landing_of_a_risk_step_its_counterpart(
    risk: tuple[FakeGit, FakeTracker],
) -> None:
    repo, tracker = risk
    main, tree = repo.checkout, repo.checkout.parent / "project.worktrees" / WORKTREE
    run(["start", "R-0001"], main, repo, tracker)
    started = held(tracker)
    run(["start", "T-0001"], tree, repo, tracker)
    run(["block", "R-0001", "--reason", "r", "--waiting-on", "x"], tree, repo, tracker)
    blocked = held(tracker)
    run(["unblock", "R-0001"], tree, repo, tracker)
    unblocked = held(tracker)
    (tree / "work.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(tree, "feat: the work", "work.txt")
    run(["complete", "T-0001", "--commit", done], tree, repo, tracker)
    land = ["land", "R-0001", "--answer", "mitigated", "--decision", "keyed", "--message", "m"]
    landed = run(land, main, repo, tracker)
    assert (started, blocked, unblocked, held(tracker)) == (
        ("Doing", frozenset({"risk"})),
        ("Doing", frozenset({"risk", "blocked"})),
        ("Doing", frozenset({"risk"})),
        ("Done", frozenset({"risk"})),
    )
    assert landed.status == 0


@COUNTERPART
@pytest.mark.parametrize("answer", ["resolved", "accepted"])
def test_a_risk_completed_with_no_commit_and_never_started_is_done_in_the_tracker(
    tmp_path: Path, answer: str
) -> None:
    repo, tracker = mapped(tmp_path)
    run(RISK, repo.checkout, repo, tracker)
    run(PUSH, repo.checkout, repo, tracker)
    closed = run(
        ["complete", "R-0001", "--decision", "d", "--answer", answer], repo.checkout, repo, tracker
    )
    shown = run(["show", "R-0001"], repo.checkout, repo, tracker).out
    assert (closed.status, held(tracker)[0], "started" in shown) == (0, "Done", False)


@COUNTERPART
def test_a_risk_completed_as_occurred_after_a_bug_is_filed_during_it_is_done(
    tmp_path: Path,
) -> None:
    repo, tracker = mapped(tmp_path)
    bug = ["add", "bug", "A bug", "--observed", "o", "--expected", "e", "--steps", "s"]
    run(RISK, repo.checkout, repo, tracker)
    run([*bug, "--seen-on", "0.58.0", "--filed-during", "R-0001"], repo.checkout, repo, tracker)
    run(PUSH, repo.checkout, repo, tracker)
    closed = run(
        ["complete", "R-0001", "--decision", "d", "--answer", "occurred"],
        repo.checkout,
        repo,
        tracker,
    )
    assert (closed.status, held(tracker, "AB#2")[0]) == (0, "Done")


@COUNTERPART
def test_a_risk_completed_as_mitigated_once_what_it_depends_on_is_completed_is_done(
    tmp_path: Path,
) -> None:
    repo, tracker = mapped(tmp_path)
    main = repo.checkout
    story = ["add", "story", "A story", "--given", "g", "--when", "w", "--then", "t"]
    for argv in (
        story,
        ["add", "task", "t", "--parent", "S-0001", "--output", "work.txt", "--check", "make"],
    ):
        run(argv, main, repo, tracker)
    run([*RISK, "--depends-on", "S-0001"], main, repo, tracker)
    run(PUSH, main, repo, tracker)
    run(["start", "S-0001"], main, repo, tracker)
    tree = main.parent / "project.worktrees" / "S-0001-a-story"
    run(["start", "T-0001"], tree, repo, tracker)
    (tree / "work.txt").write_text("the work\n", encoding="utf-8")
    run(
        ["complete", "T-0001", "--commit", repo.commit_all(tree, "feat: w", "work.txt")],
        tree,
        repo,
        tracker,
    )
    run(["land", "S-0001", "--message", "m"], main, repo, tracker)
    closed = run(
        ["complete", "R-0001", "--decision", "d", "--answer", "mitigated"], main, repo, tracker
    )
    assert (closed.status, held(tracker, "AB#2")[0]) == (0, "Done")


@COUNTERPART
def test_a_risk_removed_is_removed_in_the_tracker(tmp_path: Path) -> None:
    repo, tracker = mapped(tmp_path)
    run(RISK, repo.checkout, repo, tracker)
    run(PUSH, repo.checkout, repo, tracker)
    run(["remove", "R-0001", "--reason", "no"], repo.checkout, repo, tracker)
    assert held(tracker)[0] == "Removed"


@COUNTERPART
def test_a_risk_completed_before_its_first_push_is_created_done(tmp_path: Path) -> None:
    repo, tracker = mapped(tmp_path)
    run(RISK, repo.checkout, repo, tracker)
    run(
        ["complete", "R-0001", "--decision", "d", "--answer", "accepted"],
        repo.checkout,
        repo,
        tracker,
    )
    run(PUSH, repo.checkout, repo, tracker)
    assert [(each.title, each.state) for each in tracker.created] == [
        ("The cache goes stale", "Done")
    ]


def started(tmp_path: Path, push: bool) -> tuple[FakeGit, FakeTracker, Path]:
    """A Risk with its Task completed, the merge through a pull request, pushed or not."""
    repo, tracker = mapped(tmp_path, PULL)
    repo.track("main")
    main, tree = repo.checkout, repo.checkout.parent / "project.worktrees" / WORKTREE
    steps = ([*RISK, "--complexity", "low"], TASK, *([PUSH] if push else []), ["start", "R-0001"])
    for argv in steps:
        assert run(argv, main, repo, tracker).status == 0, argv
    run(["start", "T-0001"], tree, repo, tracker)
    (tree / "work.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(tree, "feat: the work", "work.txt")
    run(["complete", "T-0001", "--commit", done], tree, repo, tracker)
    repo.track("main")
    return repo, tracker, main


LAND = ["land", "R-0001", "--answer", "mitigated", "--decision", "keyed"]


@COUNTERPART
def test_a_risk_lands_through_a_pull_request_once_it_has_a_counterpart(tmp_path: Path) -> None:
    repo, tracker, main = started(tmp_path, push=True)
    opened = run(LAND, main, repo, tracker)
    merge = repo.merge_on_origin(BRANCH, "Merge pull request 1")
    tracker.pulls[0] = Completed(tracker.pulls[0].url, merge)
    landed = run(LAND, main, repo, tracker)
    assert (opened.status, "waits for the merge" in opened.out) == (0, True)
    assert (landed.status, landed.out.startswith("landed R-0001"), held(tracker)[0]) == (
        0,
        True,
        "Done",
    )


@KEYS
def test_a_risk_not_pushed_is_refused_a_landing_through_a_pull_request_naming_the_push(
    tmp_path: Path,
) -> None:
    repo, tracker, main = started(tmp_path, push=False)
    refused = run(LAND, main, repo, tracker)
    assert (refused.status, "run fgraph tracker push first" in refused.err) == (2, True)
