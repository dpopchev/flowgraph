"""The criterion of S-0404: a session pushes the record to the tracker with the tool tracker_push of
fgraph mcp where tracker.approver is agent, and nowhere else.

Run end to end in process on the fake git and the fake tracker: a completed Story that was never
pushed, to land through a pull request. The command typed with no flag pushes under either value.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, Session
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import (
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

LEFT_OUT = ""
AGENT = 'approver = "agent"\n'
DEVELOPER = 'approver = "developer"\n'
REFUSAL = (
    "fgraph tracker push cannot push for a session: tracker.approver = developer -- the developer"
    " runs fgraph tracker push on the command line"
)
NO_COUNTERPART = (
    "S-0001 cannot land through a pull request: it has no counterpart in the tracker -- run"
    " fgraph tracker push first"
)


@dataclass
class Ready:
    """A completed Story never pushed, to land through a pull request."""

    checkout: Path
    repo: FakeGit
    tracker: FakeTracker

    def land(self) -> Outcome:
        """The run of fgraph land of the Story."""
        return fgraph(LAND, self.checkout, self.repo, self.tracker)

    def call(self) -> dict[str, Any]:
        """The result of the call of the tool tracker_push by a session."""
        session = Session(
            self.checkout,
            open_git=self.repo.open_git,
            open_tracker=self.tracker.open,
            load_config=read_config,
        )
        return session.call("tracker_push", directory=str(self.checkout))["result"]


def ready(tmp_path: Path, key: str) -> Ready:
    """The Story ready, the line of tracker.approver written as given."""
    repo, tracker = FakeGit(tmp_path / "project"), FakeTracker()
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK):
        fgraph(argv, checkout, repo, tracker)
    text = f"{DEVELOPMENT}{PULL}{MAPPING}{token_line(tmp_path)}{key}"
    config.write_text(text, encoding="utf-8")
    repo.commit_all(checkout, "chore: map the tracker", ".fgraph/config.toml")
    fgraph(["start", "S-0001"], checkout, repo, tracker)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, tracker)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo, tracker)
    repo.track("main")
    return Ready(checkout, repo, tracker)


@pytest.mark.parametrize("key", [LEFT_OUT, AGENT], ids=["left out", "agent"])
class TestTheToolUnderAgent:
    def test_the_call_answers_the_counterpart_created(self, tmp_path: Path, key: str) -> None:
        assert "S-0001\tAB#1" in ready(tmp_path, key).call()["content"][0]["text"]

    def test_the_landing_after_it_opens_the_pull_request(self, tmp_path: Path, key: str) -> None:
        story = ready(tmp_path, key)
        story.call()
        assert story.land().out == OPENED


class TestTheToolUnderDeveloper:
    def test_the_call_is_an_error_that_names_the_key(self, tmp_path: Path) -> None:
        reply = ready(tmp_path, DEVELOPER).call()
        assert reply["content"][0]["text"].endswith(REFUSAL)

    def test_the_call_creates_nothing(self, tmp_path: Path) -> None:
        story = ready(tmp_path, DEVELOPER)
        story.call()
        assert story.tracker.created == []

    def test_the_landing_after_it_refuses_as_before(self, tmp_path: Path) -> None:
        story = ready(tmp_path, DEVELOPER)
        story.call()
        refused = story.land()
        assert (refused.status, refused.err.splitlines()[-1]) == (
            2,
            f"fgraph: error: {NO_COUNTERPART}",
        )


@pytest.mark.parametrize("key", [DEVELOPER, AGENT], ids=["developer", "agent"])
def test_the_command_typed_creates_the_counterpart(tmp_path: Path, key: str) -> None:
    story = ready(tmp_path, key)
    fgraph(["tracker", "push"], story.checkout, story.repo, story.tracker)
    assert len(story.tracker.created) == 1
