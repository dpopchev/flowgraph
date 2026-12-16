"""A push brings in step the counterpart of an item whose completion no move of this checkout
stepped, as one the record brought by a pull request completes (B-0212)."""

import dataclasses
from dataclasses import dataclass
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from flowgraph.tracker.port import Step
from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import under_agent
from tests.tracker.landing import LAND, fgraph, pushed
from tests.tracker.pushed import FakeTracker

pytestmark = pytest.mark.functional
PUSH = ["tracker", "push"]
WARN = (
    "[WARN] S-0001 AB#1 left as it is: it is {held} in the tracker, "
    "the record implies Done -- fgraph tracker pull resolves it\n"
)


@dataclass
class Guarding(FakeTracker):
    """Honours Step.accepted, as the port of Azure DevOps does."""

    def step(self, each: Step) -> str | None:  # pyright: ignore[reportIncompatibleMethodOverride]
        held = self.held.get(each.name)
        if each.accepted and held and held[0] not in (each.state, *each.accepted):
            return held[0]
        super().step(each)
        return None


def _untracked(*args: object, **kwargs: object):
    """The configuration with no tracker named: a checkout where no move reaches it."""
    config = read_config(*args, **kwargs)  # pyright: ignore[reportArgumentType]
    return dataclasses.replace(config, tracker=dataclasses.replace(config.tracker, name=None))


@pytest.fixture
def arrived(tmp_path: Path) -> tuple[Path, FakeGit, Guarding]:
    """S-0001 merged, its push refused, then completed by a command that reaches no tracker."""
    repo = FakeGit(tmp_path / "project")
    tracker = Guarding(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge"))
    checkout = pushed(tmp_path, repo, tracker)
    under_agent(checkout, repo)
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8") + "[delivery]\npush = true\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: push on", ".fgraph/config.toml")
    repo.track("main")
    repo.refused_pushes.add("main")
    fgraph(LAND, checkout, repo, tracker)
    merged = ["complete", "S-0001", "--commit", repo.at("main").sha]
    fgraph_on_fake(
        merged,
        checkout,
        repo,
        record=False,
        load_config=_untracked,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
    )
    return checkout, repo, tracker


def test_a_push_steps_the_counterpart_of_a_completion_no_move_stepped(
    arrived: tuple[Path, FakeGit, Guarding],
) -> None:
    checkout, repo, tracker = arrived
    fgraph(PUSH, checkout, repo, tracker)
    assert tracker.held["AB#1"][0] == "Done"


def test_a_push_of_a_completion_no_move_stepped_prints_nothing(
    arrived: tuple[Path, FakeGit, Guarding],
) -> None:
    checkout, repo, tracker = arrived
    assert fgraph(PUSH, checkout, repo, tracker).err == ""


def test_a_removal_made_in_the_tracker_is_still_left_as_it_is(
    arrived: tuple[Path, FakeGit, Guarding],
) -> None:
    checkout, repo, tracker = arrived
    tracker.held["AB#1"] = ("Removed", frozenset({"story"}))
    assert fgraph(PUSH, checkout, repo, tracker).err == WARN.format(held="Removed")


def test_a_person_moving_it_back_to_doing_after_the_push_is_still_left_as_it_is(
    arrived: tuple[Path, FakeGit, Guarding],
) -> None:
    checkout, repo, tracker = arrived
    fgraph(PUSH, checkout, repo, tracker)
    tracker.held["AB#1"] = ("Doing", frozenset({"story"}))
    assert fgraph(PUSH, checkout, repo, tracker).err == WARN.format(held="Doing")
