"""A Story pushed to the tracker after its start lands through its pull request (B-0162).

Its external name is written in the file its worktree holds, so the landing reads it there and
opens the pull request linked to its counterpart, not refused as one with no counterpart. Run on
the fake of the port of git and the fake tracker; no socket is opened.
"""

from pathlib import Path

import pytest

from tests.functional.fake_git import FakeGit
from tests.functional.test_land_tracker_open import (
    ADD_STORY,
    ADD_TASK,
    DEVELOPMENT,
    LAND,
    OPENED,
    PULL,
    WORKTREE,
    fgraph,
)
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional


def test_a_story_pushed_after_its_start_opens_its_pull_request(tmp_path: Path) -> None:
    repo, tracker = FakeGit(tmp_path / "project"), FakeTracker()
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{DEVELOPMENT}{PULL}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: map the tracker")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"], ["tracker", "push"]):
        fgraph(argv, checkout, repo, tracker)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, tracker)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo, tracker)
    repo.track("main")
    assert fgraph(LAND, checkout, repo, tracker).out == OPENED
