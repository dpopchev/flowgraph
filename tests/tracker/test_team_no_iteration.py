"""A team with no current iteration gives none: its 404 reads as no iteration, the plan prints a
dash with its source and the push refuses naming the key and the team; any other failure raises."""

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_team import team_read_by
from flowgraph.tracker.port import Port, TrackerAccess, TrackerError
from flowgraph.tracker.port_team import TeamDefaults
from tests.tracker.pushed import MAPPING, FakeTracker, recorded, run

pytestmark = pytest.mark.command

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
AREA = {"defaultValue": "Proj\\Area"}
NO_ITERATION = Answer(
    404,
    json.dumps(
        {"message": "No current iteration was found. No iteration contains today's date."}
    ).encode(),
)
PLAN = ["tracker", "plan"]
PUSH = ["tracker", "push"]
AREA_KEY = 'area = "Proj"\n'
ITERATION_KEY = 'iteration = "Proj\\\\Sprint 1"\n'
TEAM = 'team = "my team"\n'
GIVEN = TeamDefaults("Proj\\Team Area", None)


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def read_iteration(answer: Answer) -> TeamDefaults:
    """Read the defaults of the team `my team`, the area answered and the iteration as given."""
    settings = Answer(200, b"{}")
    send = FakeSend([Answer(200, json.dumps(AREA).encode()), answer, settings])
    return team_read_by(send, ACCESS)("my team")


def test_a_404_of_the_current_iteration_reads_as_no_iteration() -> None:
    assert read_iteration(NO_ITERATION) == TeamDefaults("Proj\\Area", None)


def test_another_failure_of_the_current_iteration_still_raises() -> None:
    with pytest.raises(TrackerError):
        read_iteration(Answer(500, b"{}"))


@dataclass
class NoIterationTracker(FakeTracker):
    """A tracker whose team gives an area and no current iteration, keeping each team asked."""

    read: list[str] = field(default_factory=list)

    def open(self, access: TrackerAccess) -> Port:
        """Open the tracker with the read of a team added to the port."""
        return replace(super().open(access), read_team=self.read_team)

    def read_team(self, team: str) -> TeamDefaults:
        """Keep the team asked for and give its area and no iteration."""
        self.read.append(team)
        return GIVEN


def test_the_plan_prints_a_dash_for_the_iteration_and_its_source(tmp_path: Path) -> None:
    tracker = NoIterationTracker()
    recorded(tmp_path, MAPPING.replace(AREA_KEY, "").replace(ITERATION_KEY, "") + TEAM)
    planned = run(PLAN, tmp_path, tracker)
    assert (planned.status, planned.out.splitlines()[-2:]) == (
        0,
        [
            "# area: Proj\\Team Area (tracker.team my team)",
            "# iteration: - (tracker.team my team)",
        ],
    )


def test_a_set_area_still_shows_with_its_key_as_the_source(tmp_path: Path) -> None:
    tracker = NoIterationTracker()
    recorded(tmp_path, MAPPING.replace(ITERATION_KEY, "") + TEAM)
    planned = run(PLAN, tmp_path, tracker)
    assert planned.out.splitlines()[-2:] == [
        "# area: Proj (tracker.area)",
        "# iteration: - (tracker.team my team)",
    ]


def test_the_push_refuses_naming_the_iteration_and_the_team_before_any_create(
    tmp_path: Path,
) -> None:
    tracker = NoIterationTracker()
    recorded(tmp_path, MAPPING.replace(AREA_KEY, "").replace(ITERATION_KEY, "") + TEAM)
    pushed = run(PUSH, tmp_path, tracker)
    assert (pushed.status, tracker.created) == (2, [])
    assert "tracker.iteration" in pushed.err and "my team" in pushed.err
