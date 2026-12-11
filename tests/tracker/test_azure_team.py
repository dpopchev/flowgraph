"""The read of the default area and the current iteration of a team from Azure DevOps, offline."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_team import team_read_by
from flowgraph.tracker.port import Port, TokenRefusedError, TrackerAccess, TrackerError
from flowgraph.tracker.port_team import TeamDefaults

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
BASE = "https://dev.azure.com/org/Proj/my%20team/_apis/work/teamsettings"
AREA = {"defaultValue": "Proj\\Area"}
ITERATION = {"value": [{"path": "Proj\\Sprint 1"}]}


def json_answer(value: object, status: int = 200) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(status, json.dumps(value).encode())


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


def test_the_defaults_are_the_default_area_and_the_current_iteration() -> None:
    got, _ = read([json_answer(AREA), json_answer(ITERATION)])
    assert got == TeamDefaults("Proj\\Area", "Proj\\Sprint 1")


def test_the_two_urls_are_those_of_the_team_with_its_name_quoted() -> None:
    _, send = read([json_answer(AREA), json_answer(ITERATION)])
    assert [(each.method, each.url) for each in send.sent] == [
        ("GET", f"{BASE}/teamfieldvalues?api-version=7.1"),
        ("GET", f"{BASE}/iterations?$timeframe=current&api-version=7.1"),
    ]


def test_an_empty_answer_gives_none_for_that_value() -> None:
    got, _ = read([json_answer({}), json_answer({"value": []}), json_answer({})])
    assert got == TeamDefaults(None, None)


@pytest.mark.parametrize("status", [401, 203])
def test_a_refused_token_raises_token_refused(status: int) -> None:
    with pytest.raises(TokenRefusedError):
        read([Answer(status, b"")])


def test_another_failure_raises_a_tracker_error_without_the_token() -> None:
    with pytest.raises(TrackerError) as failure:
        read([Answer(500, b"made-up-token")])
    assert "made-up-token" not in str(failure.value)


def test_a_port_with_no_read_team_refuses_naming_the_team() -> None:
    port = Port(lambda _: pytest.fail("no"), lambda _: None)
    with pytest.raises(TrackerError, match="my team"):
        port.read_team("my team")
