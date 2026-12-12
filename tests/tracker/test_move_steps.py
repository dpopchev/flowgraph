"""Every move of a work item brings its counterpart in step; a tracker not reached is a warning.

Run end to end on the fake git of the tests and the fake tracker of tests/tracker/pushed.py; no
socket is opened, and the token is a file the test writes.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import ExternalName, Step, TokenRefusedError
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, TOKEN, FakeTracker, token_line

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
SETUP = (
    ["add", "feature", "A feature", "--criterion", "a criterion"],
    ["add", "story", "First", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "A task", "--parent", "S-0001", "--output", "one.txt", "--check", "make test"],
    ["add", "story", "Second", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "Another", "--parent", "S-0002", "--output", "two.txt", "--check", "make test"],
)
BLOCK = ["block", "S-0001", "--reason", "stuck", "--waiting-on", "me"]


class RefusingStep(FakeTracker):
    """A tracker that refuses the token of a step."""

    def step(self, each: Step) -> None:
        """Refuse as a tracker does a token it does not know."""
        raise TokenRefusedError("PATCH returned 401")


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git, the tracker given, every check passing."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
    )


def record(tmp_path: Path, mapping: str) -> FakeGit:
    """A repository with the development on, the mapping given and a Feature of two Stories."""
    repo = FakeGit(tmp_path / "project")
    config = repo.checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n" + mapping, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    for argv in SETUP:
        run(argv, repo.checkout, repo, FakeTracker())
    return repo


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of a record mapped to the tracker, its token a file the test wrote."""
    (tmp_path / "project").mkdir()
    return record(tmp_path, MAPPING + token_line(tmp_path / "project"))


@pytest.fixture
def pushed(repo: FakeGit) -> FakeTracker:
    """The tracker the record is pushed to: F-0001 is AB#1, S-0001 AB#2 and S-0002 AB#3."""
    tracker = FakeTracker()
    run(PUSH, repo.checkout, repo, tracker)
    return tracker


def started(repo: FakeGit, tracker: FakeTracker) -> Path:
    """Start F-0001, and S-0001 with it, in the checkout; the worktree it makes."""
    said = run(["start", "F-0001"], repo.checkout, repo, tracker).out.splitlines()[-1]
    return Path(said.split(" in ", 1)[1])


def step_of(name: str, tracker: FakeTracker) -> Step:
    """The last step the tracker took of the counterpart of that name."""
    return [each for each in tracker.stepped if each.name == name][-1]


def test_the_first_start_steps_the_feature_and_the_story(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    before = len(pushed.stepped)
    started(repo, pushed)
    assert [(each.name, each.state) for each in pushed.stepped[before:]] == [
        ("AB#1", "Doing"),
        ("AB#2", "Doing"),
    ]


def test_a_block_adds_the_blocked_tag(repo: FakeGit, pushed: FakeTracker) -> None:
    worktree = started(repo, pushed)
    run(BLOCK, worktree, repo, pushed)
    assert step_of("AB#2", pushed) == Step(
        ExternalName("AB#2"), "Doing", "story", "blocked", True, ("To Do", "Doing")
    )


def test_an_unblock_removes_the_blocked_tag(repo: FakeGit, pushed: FakeTracker) -> None:
    worktree = started(repo, pushed)
    run(BLOCK, worktree, repo, pushed)
    run(["unblock", "S-0001"], worktree, repo, pushed)
    assert [each.blocked for each in pushed.stepped if each.name == "AB#2"][-2:] == [True, False]


def test_a_block_run_in_the_worktree_of_its_item_steps_the_counterpart(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    worktree = started(repo, pushed)
    run(BLOCK, worktree, repo, pushed)
    assert step_of("AB#2", pushed).blocked is True


def test_a_land_steps_the_story_to_the_state_of_completed(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    worktree = started(repo, pushed)
    run(["start", "T-0001"], worktree, repo, pushed)
    (worktree / "one.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work")
    run(["complete", "T-0001", "--commit", done], worktree, repo, pushed)
    run(["land", "S-0001", "--message", "feat: land S-0001"], repo.checkout, repo, pushed)
    assert step_of("AB#2", pushed).state == "Done"


def test_a_remove_steps_the_story_to_the_state_of_removed(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    run(["remove", "S-0002", "--reason", "not wanted"], repo.checkout, repo, pushed)
    assert step_of("AB#3", pushed).state == "Removed"


def test_a_feature_removed_steps_its_work_items_too(repo: FakeGit, pushed: FakeTracker) -> None:
    run(["remove", "F-0001", "--reason", "not wanted"], repo.checkout, repo, pushed)
    assert {(each.name, each.state) for each in pushed.stepped} >= {
        ("AB#1", "Removed"),
        ("AB#2", "Removed"),
        ("AB#3", "Removed"),
    }


def test_a_missing_token_is_a_warning_and_the_move_stands(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    (repo.checkout / "token.txt").unlink()
    done = run(["start", "F-0001"], repo.checkout, repo, pushed)
    assert (done.status, done.err.startswith("[WARN] tracker not reached: F-0001, S-0001 -- ")) == (
        0,
        True,
    )


def test_a_refused_token_is_a_warning_that_never_shows_the_token(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    done = run(["start", "F-0001"], repo.checkout, repo, RefusingStep())
    assert (done.status, "[WARN] tracker not reached" in done.err, TOKEN in done.err) == (
        0,
        True,
        False,
    )


def test_the_next_push_brings_in_step_what_a_move_left_behind(
    repo: FakeGit, pushed: FakeTracker
) -> None:
    run(["start", "F-0001"], repo.checkout, repo, RefusingStep())
    run(PUSH, repo.checkout, repo, pushed)
    assert step_of("AB#2", pushed).state == "Doing"


def test_a_record_with_no_tracker_table_makes_no_call(tmp_path: Path) -> None:
    repo = record(tmp_path, "")
    tracker = FakeTracker()
    worktree = started(repo, tracker)
    run(BLOCK, worktree, repo, tracker)
    assert tracker.opened == []
