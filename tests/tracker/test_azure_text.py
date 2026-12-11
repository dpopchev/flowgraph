"""The write of the text of a counterpart in Azure DevOps: one PATCH of its title and description.

Through a fake send: no socket is opened and no token is read.
"""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest, request_json
from flowgraph.tracker.azure_send import open_azure
from flowgraph.tracker.azure_text import texted_by
from flowgraph.tracker.port import (
    ExternalName,
    Port,
    Text,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

pytestmark = pytest.mark.edge

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
URL = "https://dev.azure.com/org/Proj/_apis/wit/workitems/12?api-version=7.1"
TEXT = Text(ExternalName("AB#12"), "A title", "One line\nA <b> & more")


@dataclass
class FakeSend:
    """Azure DevOps that answers each request with one answer, keeping each."""

    answer: Answer
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the answer."""
        self.sent.append(request)
        return self.answer


def run(answer: Answer, text: Text = TEXT) -> FakeSend:
    """Write the text through a fake send giving the answer."""
    send = FakeSend(answer)
    texted_by(send, ACCESS)(text)
    return send


def test_a_text_is_one_patch_of_the_counterpart() -> None:
    sent = run(Answer(200, b"{}")).sent
    assert [(each.method, each.url) for each in sent] == [("PATCH", URL)]


def test_the_patch_writes_the_title_and_the_description_escaped_a_new_line_as_br() -> None:
    sent = run(Answer(200, b"{}")).sent[0]
    assert json.loads(request_json(sent)) == [
        {"op": "add", "path": "/fields/System.Title", "value": "A title"},
        {
            "op": "add",
            "path": "/fields/System.Description",
            "value": "One line<br>A &lt;b&gt; &amp; more",
        },
    ]


@pytest.mark.parametrize("answer", [Answer(401, b""), Answer(203, b"<html>")])
def test_a_refused_token_raises_token_refused(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError):
        run(answer)


def test_another_failure_raises_a_tracker_error_never_naming_the_token() -> None:
    with pytest.raises(TrackerError) as failure:
        run(Answer(500, b"made-up-token"))
    assert "made-up-token" not in str(failure.value)


def test_a_port_given_no_write_of_text_refuses_it_naming_the_counterpart() -> None:
    port = Port(lambda _: ExternalName("AB#1"), lambda _: None)
    with pytest.raises(TrackerError, match=r"^the tracker writes no text of AB#12$"):
        port.write_text(TEXT)


def test_the_port_of_azure_devops_writes_the_text_by_texted_by() -> None:
    assert open_azure(ACCESS).write_text.__qualname__ == "texted_by.<locals>.write"
