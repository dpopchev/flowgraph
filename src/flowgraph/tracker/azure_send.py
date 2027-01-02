"""The shell of Azure DevOps: the requests of azure sent over HTTPS with urllib."""

import urllib.error
import urllib.request
from http.client import HTTPException

from flowgraph.tracker.azure import (
    Answer,
    AzureRequest,
    Send,
    basic_header,
    content_type,
    created_by,
    request_json,
)
from flowgraph.tracker.azure_pull import approved_by, completed_by, found_by, opened_by
from flowgraph.tracker.azure_read import read_by
from flowgraph.tracker.azure_step import stepped_by
from flowgraph.tracker.azure_team import team_read_by
from flowgraph.tracker.azure_text import texted_by
from flowgraph.tracker.port import Port, TrackerAccess, TrackerError

# The seconds a call waits for its answer.
TIMEOUT = 60


def sender(token: str) -> Send:
    """Adapter: the send of a request with the token as a Basic header, its answer whatever its
    status. Raises TrackerError naming the method and the url when no answer comes."""
    authorization = basic_header(token)

    def send(request: AzureRequest) -> Answer:
        headers = {"Authorization": authorization, "Content-Type": content_type(request)}
        sent = request.body or request.document is not None
        http = urllib.request.Request(
            request.url,
            data=request_json(request) if sent else None,
            method=request.method,
            headers=headers,
        )
        try:
            with urllib.request.urlopen(http, timeout=TIMEOUT) as response:
                return Answer(response.status, response.read())
        except urllib.error.HTTPError as error:
            reason = error.headers.get("X-TFS-ServiceError", "") or ""
            return Answer(error.code, error.read() if error.fp is not None else b"", reason)
        except (HTTPException, OSError) as error:
            raise TrackerError(f"{request.method} {request.url} got no answer") from error

    return send


def open_azure(access: TrackerAccess) -> Port:
    """Adapter: the port to the project of Azure DevOps the access names."""
    send = sender(access.token)
    return Port(
        created_by(send, access),
        stepped_by(send, access),
        opened_by(send),
        found_by(send),
        approved_by(send),
        completed_by(send),
        read_by(send, access),
        texted_by(send, access),
        team_read_by(send, access),
    )
