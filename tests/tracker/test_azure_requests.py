"""The requests to Azure DevOps a push sends, and the answers it reads, without the network."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import (
    Answer,
    AzureRequest,
    PatchOp,
    basic_header,
    create_request,
    created_by,
    request_json,
    state_request,
)
from flowgraph.tracker.port import (
    Counterpart,
    ExternalName,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

pytestmark = pytest.mark.edge

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
STORY = Counterpart("A story", "Issue", "Doing", "story", "Proj", "Proj\\Sprint 1", None)
UNDER = Counterpart(
    "A story", "Issue", "Doing", None, "Proj", "Proj\\Sprint 1", ExternalName("AB#7")
)
BASE = "https://dev.azure.com/org/Proj/_apis/wit/workitems"


def answered(item: int, state: str) -> Answer:
    """The answer of Azure DevOps to a write of the work item, in that state."""
    return Answer(200, json.dumps({"id": item, "fields": {"System.State": state}}).encode())


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn with the answers given, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def test_the_create_is_a_post_to_the_type_of_the_counterpart() -> None:
    request = create_request(ACCESS, STORY)
    assert (request.method, request.url) == ("POST", f"{BASE}/$Issue?api-version=7.1")


def test_the_create_sets_the_title_the_area_the_iteration_and_the_tags() -> None:
    assert create_request(ACCESS, STORY).body == (
        PatchOp("add", "/fields/System.Title", "A story"),
        PatchOp("add", "/fields/System.AreaPath", "Proj"),
        PatchOp("add", "/fields/System.IterationPath", "Proj\\Sprint 1"),
        PatchOp("add", "/fields/System.Description", ""),
        PatchOp("add", "/fields/System.Tags", "story"),
    )


def test_the_create_sends_the_description_of_the_counterpart() -> None:
    described = Counterpart(
        "A story", "Issue", "Doing", None, "Proj", "Proj\\Sprint 1", None, "a < b\nc"
    )
    assert (
        PatchOp("add", "/fields/System.Description", "a &lt; b<br>c")
        in create_request(ACCESS, described).body
    )


def test_the_create_of_a_counterpart_under_a_parent_links_it_as_its_child() -> None:
    url = "https://dev.azure.com/org/_apis/wit/workItems/7"
    link = {"rel": "System.LinkTypes.Hierarchy-Reverse", "url": url}
    assert create_request(ACCESS, UNDER).body[-1] == PatchOp("add", "/relations/-", link)


def test_the_body_is_json_patch() -> None:
    body = json.loads(request_json(state_request(ACCESS, 7, "Done")))
    assert body == [{"op": "add", "path": "/fields/System.State", "value": "Done"}]


def test_the_state_is_a_patch_of_the_work_item() -> None:
    request = state_request(ACCESS, 7, "Done")
    assert (request.method, request.url) == ("PATCH", f"{BASE}/7?api-version=7.1")


def test_the_header_is_basic_with_the_token_after_a_colon() -> None:
    assert basic_header("abc") == "Basic OmFiYw=="


def test_a_created_counterpart_in_its_state_is_named_by_its_id() -> None:
    send = FakeSend([answered(12, "Doing")])
    assert created_by(send, ACCESS)(STORY) == ExternalName("AB#12")


def test_a_created_counterpart_in_its_state_is_sent_once() -> None:
    send = FakeSend([answered(12, "Doing")])
    created_by(send, ACCESS)(STORY)
    assert [request.method for request in send.sent] == ["POST"]


def test_a_created_counterpart_in_another_state_is_moved_to_its_state() -> None:
    send = FakeSend([answered(12, "To Do"), answered(12, "Doing")])
    created_by(send, ACCESS)(STORY)
    assert send.sent[-1] == state_request(ACCESS, 12, "Doing")


@pytest.mark.parametrize(
    "answer", [Answer(401, b""), Answer(203, b"<html>sign in</html>"), Answer(200, b"<html>")]
)
def test_a_refused_token_raises_token_refused(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError):
        created_by(FakeSend([answer]), ACCESS)(STORY)


def test_another_failure_names_the_method_the_url_and_the_status() -> None:
    message = f"^POST {BASE}/\\$Issue\\?api-version=7.1 returned 503$"
    with pytest.raises(TrackerError, match=message):
        created_by(FakeSend([Answer(503, b"busy")]), ACCESS)(STORY)


def test_a_failure_never_names_the_token() -> None:
    with pytest.raises(TrackerError) as raised:
        created_by(FakeSend([Answer(500, b"made-up-token")]), ACCESS)(STORY)
    assert "made-up-token" not in str(raised.value)


def test_an_answer_with_no_id_is_a_failure() -> None:
    with pytest.raises(TrackerError, match="no id"):
        created_by(FakeSend([Answer(200, b"{}")]), ACCESS)(STORY)
