"""The iteration of a team with no current one: its default, then its backlog iteration."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_team import team_read_by
from flowgraph.tracker.port import TrackerAccess
from flowgraph.tracker.port_team import TeamDefaults

pytestmark = pytest.mark.edge

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
SETTINGS = "https://dev.azure.com/org/Proj/my%20team/_apis/work/teamsettings?api-version=7.1"
AREA = {"defaultValue": "Proj\\Area"}
CURRENT = {"value": [{"path": "Proj\\Sprint 1"}]}
NO_CURRENT = {"value": []}
DEFAULT = {"path": "Proj\\Default"}
BACKLOG = {"path": "Proj\\Backlog"}


def json_answer(value: object) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(200, json.dumps(value).encode())


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def read(answers: list[Answer]) -> tuple[TeamDefaults, FakeSend]:
    """Read the defaults of the team `my team` through a fake send holding the answers."""
    send = FakeSend(answers)
    return team_read_by(send, ACCESS)("my team"), send


def test_a_current_iteration_wins_with_no_settings_read() -> None:
    _, send = read([json_answer(AREA), json_answer(CURRENT)])
    assert len(send.sent) == 2


def test_the_default_iteration_is_read_when_the_team_has_no_current_one() -> None:
    got, _ = read(
        [json_answer(AREA), json_answer(NO_CURRENT), json_answer({"defaultIteration": DEFAULT})]
    )
    assert got.iteration == "Proj\\Default"


def test_the_settings_are_read_with_one_get_of_the_team_settings() -> None:
    _, send = read([json_answer(AREA), json_answer(NO_CURRENT), json_answer({})])
    assert (send.sent[-1].method, send.sent[-1].url) == ("GET", SETTINGS)


def test_the_backlog_iteration_is_read_when_there_is_no_default() -> None:
    got, _ = read(
        [json_answer(AREA), json_answer(NO_CURRENT), json_answer({"backlogIteration": BACKLOG})]
    )
    assert got.iteration == "Proj\\Backlog"


def test_the_default_iteration_wins_over_the_backlog_iteration() -> None:
    got, _ = read(
        [
            json_answer(AREA),
            json_answer(NO_CURRENT),
            json_answer({"defaultIteration": DEFAULT, "backlogIteration": BACKLOG}),
        ]
    )
    assert got.iteration == "Proj\\Default"


def test_neither_field_of_the_settings_gives_none() -> None:
    got, _ = read([json_answer(AREA), json_answer(NO_CURRENT), json_answer({})])
    assert got.iteration is None


@pytest.mark.parametrize("key", ["defaultIteration", "backlogIteration"])
def test_a_settings_path_without_its_project_gets_the_project(key: str) -> None:
    got, _ = read(
        [json_answer(AREA), json_answer(NO_CURRENT), json_answer({key: {"path": "\\Sprint X"}})]
    )
    assert got.iteration == "Proj\\Sprint X"


def test_a_settings_path_that_starts_with_the_project_is_kept() -> None:
    got, _ = read(
        [json_answer(AREA), json_answer(NO_CURRENT), json_answer({"defaultIteration": DEFAULT})]
    )
    assert got.iteration == "Proj\\Default"
