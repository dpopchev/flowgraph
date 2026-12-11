"""A record on the fake of git, F-0001 and S-0001 started in a worktree, S-0002 in Backlog, pushed.

The tracker the pull reads is given by the counterparts of each item as a test moves them: the
Feature AB#1, the started Story AB#2 and the Story in Backlog AB#3, each last changed by Ada.
"""

from pathlib import Path

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import CRITERION, FakeTracker
from tests.tracker.started import PUSH, run, started

PULL = ["tracker", "pull"]
WHEN = "2026-12-11T10:00:00Z"


def seen(name: str, title: str, state: str, tags: str = "story") -> Seen:
    """What the tracker holds of a counterpart, last changed by Ada."""
    return Seen(ExternalName(name), "Issue", title, "", state, tags, "Proj", "Ada", WHEN)


def now(
    started_state: str = "Doing", started_tags: str = "story", later: str = "To Do"
) -> tuple[Seen, ...]:
    """The tracker after the push, the state and tags of AB#2 and the state of AB#3 as given."""
    return (
        seen("AB#1", "A feature", "Doing", ""),
        seen("AB#2", "first", started_state, started_tags),
        seen("AB#3", "Later", later),
    )


def pushed(tmp_path: Path) -> FakeGit:
    """The record of tests/tracker/started.py with S-0002 in Backlog, pushed once."""
    repo = started(tmp_path)
    run(["add", "story", "Later", *CRITERION], repo.checkout, repo, FakeTracker())
    run(PUSH, repo.checkout, repo, FakeTracker())
    return repo


def pull(repo: FakeGit, tracker: FakeTracker, *more: str) -> Outcome:
    """Run fgraph tracker pull on main, the words given after it."""
    return run([*PULL, *more], repo.checkout, repo, tracker)


def shown(repo: FakeGit, item: str) -> str:
    """The item as fgraph show prints it on main."""
    return run(["show", item], repo.checkout, repo, FakeTracker()).out
