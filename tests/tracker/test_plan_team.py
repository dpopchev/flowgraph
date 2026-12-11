"""A plan with tracker.team set and a key unset shows the team's area and iteration, and where
each came from; with no token it refuses; with no team it makes no call."""

from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from flowgraph.tracker.port import Port, TrackerAccess
from flowgraph.tracker.port_team import TeamDefaults
from tests.tracker.pushed import MAPPING, FakeTracker, recorded, run

pytestmark = pytest.mark.command

PLAN = ["tracker", "plan"]
AREA = 'area = "Proj"\n'
ITERATION = 'iteration = "Proj\\\\Sprint 1"\n'
TEAM = 'team = "my team"\n'


@dataclass
class TeamTracker(FakeTracker):
    """A tracker that gives the defaults of a team, keeping each team it is asked for."""

    read: list[str] = field(default_factory=list)

    def open(self, access: TrackerAccess) -> Port:
        """Open the tracker with the read of a team added to the port."""
        return replace(super().open(access), read_team=self.read_team)

    def read_team(self, team: str) -> TeamDefaults:
        """Keep the team asked for and give its defaults."""
        self.read.append(team)
        return TeamDefaults("Proj\\Team Area", "Proj\\Team Sprint")


def test_the_team_fills_both_keys_and_the_plan_says_where_each_came_from(tmp_path: Path) -> None:
    tracker = TeamTracker()
    recorded(tmp_path, MAPPING.replace(AREA, "").replace(ITERATION, "") + TEAM)
    shown = run(PLAN, tmp_path, tracker).out.splitlines()
    assert (
        "F-0001\tEpic\tDoing\t-\tProj\\Team Area\tProj\\Team Sprint" in shown
        and shown[-2:]
        == [
            "# area: Proj\\Team Area (tracker.team my team)",
            "# iteration: Proj\\Team Sprint (tracker.team my team)",
        ]
        and tracker.read == ["my team"]
    )


def test_a_set_key_wins_and_is_named_as_the_source(tmp_path: Path) -> None:
    recorded(tmp_path, MAPPING.replace(ITERATION, "") + TEAM)
    shown = run(PLAN, tmp_path, TeamTracker()).out.splitlines()
    assert shown[-2:] == [
        "# area: Proj (tracker.area)",
        "# iteration: Proj\\Team Sprint (tracker.team my team)",
    ]


def test_a_plan_with_no_token_exits_2_naming_the_key_and_prints_nothing(tmp_path: Path) -> None:
    recorded(tmp_path, MAPPING.replace(AREA, "") + TEAM, token=None)
    refused = run(PLAN, tmp_path, TeamTracker())
    assert (refused.status, "tracker.token-file" in refused.err, refused.out) == (2, True, "")


def test_a_plan_with_no_team_makes_no_call_and_prints_no_source_line(tmp_path: Path) -> None:
    tracker = TeamTracker()
    recorded(tmp_path, MAPPING.replace(AREA, ""))
    shown = run(PLAN, tmp_path, tracker)
    assert (tracker.opened, tracker.read, "#" in shown.out, shown.status) == ([], [], False, 0)
