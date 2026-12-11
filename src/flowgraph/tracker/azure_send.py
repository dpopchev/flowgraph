"""The shell of Azure DevOps: the requests of azure sent over HTTPS with urllib."""

import urllib.error
import urllib.request

from flowgraph.tracker.azure import (
    Answer,
    AzureRequest,
    Send,
    basic_header,
    created_by,
    request_json,
)
from flowgraph.tracker.azure_step import stepped_by
from flowgraph.tracker.port import Port, TrackerAccess, TrackerError

# The seconds a call waits for its answer.
TIMEOUT = 60


def sender(token: str) -> Send:
    """Adapter: the send of a request with the token as a Basic header, its answer whatever its
    status. Raises TrackerError naming the method and the url when no answer comes."""
    headers = {
        "Authorization": basic_header(token),
        "Content-Type": "application/json-patch+json",
    }

    def send(request: AzureRequest) -> Answer:
        http = urllib.request.Request(
            request.url,
            data=request_json(request) if request.body else None,
            method=request.method,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(http, timeout=TIMEOUT) as response:
                return Answer(response.status, response.read())
        except urllib.error.HTTPError as error:
            return Answer(error.code, error.read() if error.fp is not None else b"")
        except (urllib.error.URLError, TimeoutError) as error:
            raise TrackerError(f"{request.method} {request.url} got no answer") from error

    return send


def open_azure(access: TrackerAccess) -> Port:
    """Adapter: the port to the project of Azure DevOps the access names."""
    send = sender(access.token)
    return Port(created_by(send, access), stepped_by(send, access))
