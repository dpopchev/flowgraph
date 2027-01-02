"""Azure DevOps: the requests a push sends, REST api 7.1, and the answers it reads.

Pure: a request is data and an answer is data; the one effect, the send, is injected, so a test
gives a fake and the shell in azure_send gives HTTPS. No message built here holds the token.
"""

import base64
import html
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from urllib.parse import unquote

from flowgraph.record.tracker import AZURE_PREFIX
from flowgraph.tracker.port import (
    Counterpart,
    CreateCounterpart,
    ExternalName,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

HOST = "https://dev.azure.com"
API = "api-version=7.1"
# The link from a child to its parent in Azure DevOps.
PARENT = "System.LinkTypes.Hierarchy-Reverse"
# What the id of a work item is said as, in the record: AB#12.
PREFIX = AZURE_PREFIX
# The answers that mean the token was refused: 401, and the sign-in page Azure DevOps gives as 203.
REFUSED = frozenset({401, 203})


@dataclass(frozen=True)
class PatchOp:
    """One operation of a JSON-patch body of a write of a work item."""

    op: str
    path: str
    value: object


@dataclass(frozen=True)
class AzureRequest:
    """One call to Azure DevOps: its method, its url and its JSON-patch body, or the JSON
    document it sends instead, as the write of a pull request does."""

    method: str
    url: str
    body: tuple[PatchOp, ...]
    document: Mapping[str, object] | None = None


@dataclass(frozen=True)
class Answer:
    """What Azure DevOps answered: the status, the bytes of the body, and the reason it gave in
    its X-TFS-ServiceError header as sent (url-encoded), empty when it gave none."""

    status: int
    body: bytes
    service_error: str = ""


# Send the request and give the answer, whatever its status. Raises TrackerError when no answer
# comes, naming the method and the url.
Send = Callable[[AzureRequest], Answer]


def items(access: TrackerAccess) -> str:
    """The url of the work items of the project the access names."""
    return f"{HOST}/{access.organization}/{access.project}/_apis/wit/workitems"


def number(name: ExternalName) -> str:
    """The id of the work item an external name says: AB#12 gives 12."""
    return name.removeprefix(PREFIX)


def description_html(description: str) -> str:
    """The description as Azure DevOps holds it: HTML-escaped, each new line a br.

    >>> description_html("a < b\\nc")
    'a &lt; b<br>c'
    """
    return html.escape(description, quote=False).replace("\n", "<br>")


def create_request(access: TrackerAccess, counterpart: Counterpart) -> AzureRequest:
    """The POST that creates the counterpart, under its parent when it names one."""
    body = [
        PatchOp("add", "/fields/System.Title", counterpart.title),
        PatchOp("add", "/fields/System.AreaPath", counterpart.area),
        PatchOp("add", "/fields/System.IterationPath", counterpart.iteration),
        PatchOp("add", "/fields/System.Description", description_html(counterpart.description)),
    ]
    if counterpart.tags is not None:
        body.append(PatchOp("add", "/fields/System.Tags", counterpart.tags))
    if counterpart.parent is not None:
        url = f"{HOST}/{access.organization}/_apis/wit/workItems/{number(counterpart.parent)}"
        body.append(PatchOp("add", "/relations/-", {"rel": PARENT, "url": url}))
    return AzureRequest("POST", f"{items(access)}/${counterpart.type}?{API}", tuple(body))


def state_request(access: TrackerAccess, item: int, state: str) -> AzureRequest:
    """The PATCH that moves the work item to the state."""
    body = (PatchOp("add", "/fields/System.State", state),)
    return AzureRequest("PATCH", f"{items(access)}/{item}?{API}", body)


def content_type(request: AzureRequest) -> str:
    """The Content-Type of the body of the request: a document, else a JSON-patch."""
    if request.document is not None:
        return "application/json"
    return "application/json-patch+json"


def request_json(request: AzureRequest) -> bytes:
    """The body of the request, as Azure DevOps reads it: its document, else its JSON-patch."""
    if request.document is not None:
        return json.dumps(request.document).encode("utf-8")
    ops = [{"op": op.op, "path": op.path, "value": op.value} for op in request.body]
    return json.dumps(ops).encode("utf-8")


def basic_header(token: str) -> str:
    """The Authorization header of a personal access token: Basic, the token after a colon."""
    return "Basic " + base64.b64encode(f":{token}".encode()).decode("ascii")


def read(request: AzureRequest, answer: Answer) -> Mapping[str, object]:
    """The JSON object of a 2xx answer.

    Raises TokenRefusedError on 401, 203 or an answer that is no JSON object, and TrackerError
    naming the method, the url and the status on any other status not 2xx.
    """
    said = f"{request.method} {request.url} returned {answer.status}"
    if answer.status in REFUSED:
        reason = unquote(answer.service_error)
        raise TokenRefusedError(f"{said}: {reason}" if reason else said)
    if not 200 <= answer.status < 300:
        raise TrackerError(said)
    try:
        got = json.loads(answer.body)
    except ValueError as error:
        raise TokenRefusedError(f"{said} with no JSON, as a sign-in page") from error
    if not isinstance(got, dict):
        raise TokenRefusedError(f"{said} with no JSON object")
    return got


def _written(send: Send, request: AzureRequest) -> tuple[int, object]:
    """The id and the state of the work item the request writes."""
    got = read(request, send(request))
    item, fields = got.get("id"), got.get("fields")
    if not isinstance(item, int):
        raise TrackerError(f"{request.method} {request.url} answered no id")
    return item, fields.get("System.State") if isinstance(fields, dict) else None


def created_by(send: Send, access: TrackerAccess) -> CreateCounterpart:
    """The callable that creates a counterpart in the project the access names, through send.

    A counterpart Azure DevOps creates in another state than its own is moved to it at once.
    """

    def create(counterpart: Counterpart) -> ExternalName:
        item, state = _written(send, create_request(access, counterpart))
        if state != counterpart.state:
            _written(send, state_request(access, item, counterpart.state))
        return ExternalName(f"{PREFIX}{item}")

    return create
