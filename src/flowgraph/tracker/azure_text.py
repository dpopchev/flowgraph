"""Azure DevOps: the write of the text of a counterpart, one PATCH of its title and description.

Pure but for the injected send; no message built here holds the token.
"""

import html

from flowgraph.tracker.azure import API, AzureRequest, PatchOp, Send, items, number, read
from flowgraph.tracker.port import Text, TrackerAccess, WriteText


def description_html(description: str) -> str:
    """The description as Azure DevOps holds it: HTML-escaped, each new line a br.

    >>> description_html("a < b\\nc")
    'a &lt; b<br>c'
    """
    return html.escape(description, quote=False).replace("\n", "<br>")


def text_request(access: TrackerAccess, text: Text) -> AzureRequest:
    """The PATCH that writes the title and the description of the counterpart the text names."""
    body = (
        PatchOp("add", "/fields/System.Title", text.title),
        PatchOp("add", "/fields/System.Description", description_html(text.description)),
    )
    return AzureRequest("PATCH", f"{items(access)}/{number(text.name)}?{API}", body)


def texted_by(send: Send, access: TrackerAccess) -> WriteText:
    """The callable that writes the text of a counterpart through send, one PATCH.

    Raises TokenRefusedError on 401 or 203, TrackerError on any other failure, as read does.
    """

    def write(text: Text) -> None:
        sent = text_request(access, text)
        read(sent, send(sent))

    return write
