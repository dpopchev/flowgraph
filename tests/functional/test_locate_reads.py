"""U-0124: one run of fgraph asks git at most 10 times to locate its record and work tree.

Run end to end on the fake of the port of git, tests/functional/fake_git.py, which lists each ask
that locates (open_git, current_branch, ignores, find_branches, find_worktree, find_worktrees)
in `locates`. The repository holds 12 terms and 3 Stories about them, each started on its own
worktree; the run is on the checkout of main. Marked xfail until the asks are remembered.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = [
    pytest.mark.functional,
    pytest.mark.xfail(strict=True, reason="each read of a term locates the record again"),
]

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERMS = 12
STORIES = 3
MOST = 10
FLOW = (
    "term term01, last 4 weeks\n"
    "  this week  completed 0  commits 0\n"
    "  1 week ago  completed 0  commits 0\n"
    "  2 weeks ago  completed 0  commits 0\n"
    "  3 weeks ago  completed 0  commits 0\n"
    "open Bugs (0)\n"
    "can start (1)\n"
    "  S-0004\n"
)
STATUS = (
    "Backlog (1)\n"
    "  S-0004  [1 T]  Story 4\n"
    "In Progress (3)\n"
    "  S-0001  0/1 T  Story 1\n"
    "  S-0002  0/1 T  Story 2\n"
    "  S-0003  0/1 T  Story 3\n"
    "Completed (0)\n"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The checkout of main with the development on, TERMS terms, STORIES started Stories, each
    about one term and with a Task, and a Story about the first term left in the Backlog."""
    fake = FakeGit(tmp_path / "project")
    top = fake.checkout
    (top / ".fgraph").mkdir()
    config = top / ".fgraph" / "config.toml"
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    fake.commit_all(top, "chore: turn the development on")
    for number in range(1, TERMS + 1):
        argv = ["add", "term", f"term{number:02d}", "--means", "a word"]
        fgraph_on_fake(argv, top, fake)
    for number in range(1, STORIES + 2):
        story = f"S-{number:04d}"
        about = ("--about", f"term{number:02d}" if number <= STORIES else "term01")
        fgraph_on_fake(["add", "story", f"Story {number}", *CRITERION, *about], top, fake)
        argv = ["add", "task", f"Task {number}", "--parent", story, "--output", "an output"]
        fgraph_on_fake([*argv, "--check", "true"], top, fake)
    for number in range(1, STORIES + 1):
        fgraph_on_fake(["start", f"S-{number:04d}"], top, fake)
    fake.commit_all(top, "chore: the record")
    return fake


def asked(repo: FakeGit, *argv: str) -> tuple[str, list[str]]:
    """The output of one run of fgraph on the checkout and the asks that located during it."""
    repo.locates.clear()
    out = fgraph_on_fake(list(argv), repo.checkout, repo).out
    return out, list(repo.locates)


def test_flow_about_a_term_prints_its_weeks_and_locates_at_most_ten_times(repo: FakeGit) -> None:
    out, locates = asked(repo, "flow", "--about", "term01", "--weeks", "4")
    assert (out, len(locates) <= MOST) == (FLOW, True)


def test_status_prints_the_started_stories_and_locates_at_most_ten_times(repo: FakeGit) -> None:
    out, locates = asked(repo, "status")
    assert (out, len(locates) <= MOST) == (STATUS, True)
