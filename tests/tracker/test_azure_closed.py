"""A connection the tracker closes with no answer is the error of its request, offline."""

from http.client import RemoteDisconnected
from typing import Any

import pytest

from flowgraph.tracker import azure_send
from flowgraph.tracker.azure import AzureRequest
from flowgraph.tracker.port import TrackerError

URL = "https://dev.azure.com/org/Proj/_apis/wit/workitems/$Issue?api-version=7.1"


@pytest.fixture
def closed_by_tracker(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Make urlopen raise the error of a connection the tracker closed with no answer."""

    def fake_urlopen(request: object, timeout: float) -> None:
        raise RemoteDisconnected("Remote end closed connection without response")

    monkeypatch.setattr(azure_send.urllib.request, "urlopen", fake_urlopen)
    return azure_send.sender("made-up-token")


def test_a_closed_connection_raises_tracker_error(closed_by_tracker: Any) -> None:
    with pytest.raises(TrackerError) as raised:
        closed_by_tracker(AzureRequest("POST", URL, ()))
    assert str(raised.value) == f"POST {URL} got no answer"
    assert isinstance(raised.value.__cause__, RemoteDisconnected)
