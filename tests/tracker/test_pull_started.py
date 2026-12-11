"""fgraph tracker pull on main writes the text a started work item takes in the file its worktree
holds, one commit of its branch, as the push writes its external name (B-0162#3).
"""

from pathlib import Path

import pytest

from flowgraph.tracker.port import ExternalName, Seen
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import FakeTracker
from tests.tracker.started import BRANCH, ITEM_FILE, PUSH, run, started, worktree

pytestmark = pytest.mark.command

PULL = ["tracker", "pull"]
WHEN = "2026-12-11T10:00:00Z"
EDITED = (
    Seen(ExternalName("AB#1"), "Epic", "A feature", "", "Doing", "", "Proj", "Ada", WHEN),
    Seen(ExternalName("AB#2"), "Issue", "Edited by hand", "", "Doing", "", "Proj", "Ada", WHEN),
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository with F-0001 and S-0001 started and pushed, the resolution tracker."""
    made = started(tmp_path)
    run(PUSH, made.checkout, made, FakeTracker())
    config = made.checkout / ".fgraph" / "config.toml"
    held = config.read_text(encoding="utf-8")
    config.write_text(held + '"resolution-text" = "tracker"\n', encoding="utf-8")
    made.commit_all(made.checkout, "chore: take the text of the tracker")
    return made


@pytest.fixture
def pulled(repo: FakeGit) -> Outcome:
    """The outcome of the pull on main, the title of S-0001 edited in the tracker."""
    return run(PULL, repo.checkout, repo, FakeTracker(seen=EDITED))


def test_the_pull_on_main_exits_0(pulled: Outcome) -> None:
    assert (pulled.status, pulled.out) == (0, "S-0001\tAB#2\ttaken\ttitle\n")


def test_the_head_of_the_branch_holds_the_title_taken(pulled: Outcome, repo: FakeGit) -> None:
    assert b'title = "Edited by hand"' in repo.at(BRANCH).tree[ITEM_FILE]


def test_the_title_is_one_commit_of_the_branch(pulled: Outcome, repo: FakeGit) -> None:
    assert repo.files_of(repo.heads[BRANCH]) == [ITEM_FILE]


def test_nothing_is_left_uncommitted_in_the_worktree(pulled: Outcome, repo: FakeGit) -> None:
    assert repo.uncommitted(worktree(repo)) == []


def test_main_commits_the_last_written_alone(pulled: Outcome, repo: FakeGit) -> None:
    assert repo.files_of(repo.heads["main"]) == [".fgraph/tracker-last.toml"]


def test_show_on_main_prints_the_title_taken(pulled: Outcome, repo: FakeGit) -> None:
    shown = run(["show", "S-0001"], repo.checkout, repo, FakeTracker()).out
    assert shown.startswith("S-0001  Edited by hand\n")
