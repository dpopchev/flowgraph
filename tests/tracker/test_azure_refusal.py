"""The reason Azure DevOps gives of a refused token, from its X-TFS-ServiceError header, offline."""

import email.message
import urllib.error
from typing import Any

import pytest

from flowgraph.tracker import azure_send
from flowgraph.tracker.azure import Answer, AzureRequest, read
from flowgraph.tracker.port import TokenRefusedError

URL = "https://dev.azure.com/org/Proj/_apis/wit/workitems/1?api-version=7.1"
REASON = "The%20Personal%20Access%20Token%20used%20has%20expired."
SAID = "The Personal Access Token used has expired."


def refused(status: int, service_error: str | None) -> urllib.error.HTTPError:
    """The HTTPError urllib raises on a status, with the X-TFS-ServiceError header when given."""
    headers = email.message.Message()
    if service_error is not None:
        headers["X-TFS-ServiceError"] = service_error
    return urllib.error.HTTPError(URL, status, "refused", headers, None)


@pytest.fixture
def answer_with(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Make urlopen raise the HTTPError given, so the sender reads it as its answer."""

    def make(error: urllib.error.HTTPError) -> Any:
        def fake_urlopen(request: object, timeout: float) -> None:
            raise error

        monkeypatch.setattr(azure_send.urllib.request, "urlopen", fake_urlopen)
        return azure_send.sender("made-up-token")

    return make


def test_the_sender_keeps_the_service_error_of_a_401(answer_with: Any) -> None:
    send = answer_with(refused(401, REASON))
    answer = send(AzureRequest("GET", URL, ()))
    assert answer.service_error == REASON


@pytest.mark.parametrize(
    ("status", "service_error", "said"),
    [
        (401, REASON, f"GET {URL} returned 401: {SAID}"),
        (203, REASON, f"GET {URL} returned 203: {SAID}"),
        (401, "", f"GET {URL} returned 401"),
        (203, "", f"GET {URL} returned 203"),
    ],
)
def test_a_refused_answer_says_the_reason_it_gave(
    status: int, service_error: str, said: str
) -> None:
    with pytest.raises(TokenRefusedError) as raised:
        read(AzureRequest("GET", URL, ()), Answer(status, b"", service_error))
    assert str(raised.value) == said
