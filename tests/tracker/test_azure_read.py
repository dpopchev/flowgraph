"""The read of every counterpart under the area from Azure DevOps, offline."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_read import read_by
from flowgraph.tracker.port import (
    ExternalName,
    Seen,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
BASE = "https://dev.azure.com/org/Proj/_apis/wit"


def json_answer(value: object, status: int = 200) -> Answer:
    """The answer of Azure DevOps holding the value as JSON."""
    return Answer(status, json.dumps(value).encode())


def ids(*numbers: int) -> Answer:
    """The answer of the WIQL query: the work items it lists."""
    return json_answer({"workItems": [{"id": each} for each in numbers]})


def fields(number: int, title: str = "A title") -> dict[str, object]:
    """One work item of a batch answer, its fields as Azure DevOps gives them."""
    return {
        "id": number,
        "fields": {
            "System.Title": title,
            "System.WorkItemType": "Issue",
            "System.State": "Doing",
            "System.Tags": "story; mine",
            "System.AreaPath": "Proj",
            "System.Description": "<div>text</div>",
            "System.ChangedBy": {"displayName": "Ada", "uniqueName": "ada@x"},
            "System.ChangedDate": "2026-12-11T10:00:00Z",
        },
    }


def batch(*items: dict[str, object]) -> Answer:
    """The answer of a batch read of work items."""
    return json_answer({"value": list(items)})


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def read(answers: list[Answer]) -> tuple[tuple[Seen, ...], FakeSend]:
    """Read the counterparts under the area Proj through a fake send holding the answers."""
    send = FakeSend(answers)
    return read_by(send, ACCESS)("Proj"), send


def test_a_counterpart_is_read_as_seen() -> None:
    seen, _ = read([ids(7), batch(fields(7))])
    assert seen == (
        Seen(
            ExternalName("AB#7"),
            "Issue",
            "A title",
            "<div>text</div>",
            "Doing",
            "story; mine",
            "Proj",
            "Ada",
            "2026-12-11T10:00:00Z",
        ),
    )


def test_the_query_is_a_wiql_post_under_the_area() -> None:
    _, send = read([ids(7), batch(fields(7))])
    first = send.sent[0]
    assert (first.method, first.url) == ("POST", f"{BASE}/wiql?api-version=7.1")
    assert "[System.AreaPath] UNDER 'Proj'" in str(first.document)


def test_the_fields_are_read_by_batch_of_200() -> None:
    answers = [ids(*range(1, 202)), batch(fields(1)), batch(fields(201))]
    seen, send = read(answers)
    posted = [len(each.document["ids"]) for each in send.sent[1:] if each.document]  # type: ignore[index, arg-type]
    assert (posted, len(seen)) == ([200, 1], 2)


def test_no_counterpart_sends_no_batch() -> None:
    seen, send = read([ids()])
    assert (seen, len(send.sent)) == ((), 1)


@pytest.mark.parametrize("status", [401, 203])
def test_a_refused_token_raises_token_refused(status: int) -> None:
    with pytest.raises(TokenRefusedError):
        read([Answer(status, b"")])


def test_another_failure_raises_a_tracker_error_without_the_token() -> None:
    with pytest.raises(TrackerError) as failure:
        read([Answer(500, b"made-up-token")])
    assert "made-up-token" not in str(failure.value)
