"""A push puts the counterparts in the area and iteration of the team where those keys are
unset, a set key winning; the team is read once, and only when a key is unset."""

from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from flowgraph.tracker.port import Port, TrackerAccess, TrackerError
from flowgraph.tracker.port_team import TeamDefaults
from tests.tracker.pushed import MAPPING, FakeTracker, recorded, run

pytestmark = pytest.mark.command

PUSH = ["tracker", "push"]
AREA = 'area = "Proj"\n'
ITERATION = 'iteration = "Proj\\\\Sprint 1"\n'
TEAM = 'team = "my team"\n'
GIVEN = TeamDefaults("Proj\\Team Area", "Proj\\Team Sprint")


@dataclass
class TeamTracker(FakeTracker):
    """A tracker that gives the defaults of a team, keeping each team it is asked for."""

    gives: TeamDefaults = GIVEN
    read: list[str] = field(default_factory=list)
    failure: TrackerError | None = None

    def open(self, access: TrackerAccess) -> Port:
        """Open the tracker with the read of a team added to the port."""
        return replace(super().open(access), read_team=self.read_team)

    def read_team(self, team: str) -> TeamDefaults:
        """Keep the team asked for and give its defaults, or fail as the test says."""
        self.read.append(team)
        if self.failure is not None:
            raise self.failure
        return self.gives


def pushed(tmp_path: Path, mapping: str, tracker: TeamTracker | None = None) -> TeamTracker:
    """Push a record whose tracker table is the mapping, through a tracker giving a team."""
    held = tracker or TeamTracker()
    recorded(tmp_path, mapping)
    run(PUSH, tmp_path, held)
    return held


def test_the_team_gives_the_area_and_the_iteration_where_both_keys_are_unset(
    tmp_path: Path,
) -> None:
    held = pushed(tmp_path, MAPPING.replace(AREA, "").replace(ITERATION, "") + TEAM)
    assert {(each.area, each.iteration) for each in held.created} == {
        ("Proj\\Team Area", "Proj\\Team Sprint")
    }


def test_a_set_area_wins_over_the_team_and_the_iteration_comes_from_it(tmp_path: Path) -> None:
    held = pushed(tmp_path, MAPPING.replace(ITERATION, "") + TEAM)
    assert {(each.area, each.iteration) for each in held.created} == {("Proj", "Proj\\Team Sprint")}


def test_the_team_is_read_once_by_name_whatever_the_counterparts(tmp_path: Path) -> None:
    held = pushed(tmp_path, MAPPING.replace(AREA, "").replace(ITERATION, "") + TEAM)
    assert (held.read, len(held.created) > 1) == (["my team"], True)


def test_the_team_is_not_read_when_both_keys_are_set(tmp_path: Path) -> None:
    held = pushed(tmp_path, MAPPING + TEAM)
    assert (held.read, {each.area for each in held.created}) == ([], {"Proj"})


def test_a_team_giving_no_area_refuses_naming_the_key_and_the_team(tmp_path: Path) -> None:
    recorded(tmp_path, MAPPING.replace(AREA, "") + TEAM)
    held = TeamTracker(gives=TeamDefaults(None, "Proj\\Team Sprint"))
    refused = run(PUSH, tmp_path, held)
    assert (refused.status, "tracker.area" in refused.err, "my team" in refused.err) == (
        2,
        True,
        True,
    )


def test_a_team_giving_no_area_creates_nothing(tmp_path: Path) -> None:
    held = pushed(
        tmp_path, MAPPING.replace(AREA, "") + TEAM, TeamTracker(gives=TeamDefaults(None, None))
    )
    assert held.created == []


def test_a_team_read_that_fails_ends_the_push_with_nothing_created(tmp_path: Path) -> None:
    held = pushed(
        tmp_path,
        MAPPING.replace(AREA, "") + TEAM,
        TeamTracker(failure=TrackerError("GET https://x returned 500")),
    )
    assert held.created == []


def test_an_unset_area_with_no_team_still_opens_no_tracker(tmp_path: Path) -> None:
    held = pushed(tmp_path, MAPPING.replace(AREA, ""))
    assert (held.opened, held.read) == ([], [])
