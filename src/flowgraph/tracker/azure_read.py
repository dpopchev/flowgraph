"""Azure DevOps: the read of every counterpart under an area, a WIQL query then batches.

Pure but for the injected send; no message built here holds the token.
"""

from collections.abc import Mapping

from flowgraph.tracker.azure import API, HOST, PREFIX, AzureRequest, Send, read
from flowgraph.tracker.port import ExternalName, ReadCounterparts, Seen, TrackerAccess

# The work items a batch read takes at most.
BATCH = 200
FIELDS = (
    "System.Title",
    "System.WorkItemType",
    "System.State",
    "System.Tags",
    "System.AreaPath",
    "System.Description",
    "System.ChangedBy",
    "System.ChangedDate",
)


def _text(value: object) -> str:
    """The text of a field; an absent one is empty."""
    return value if isinstance(value, str) else ""


def _who(value: object) -> str:
    """The display name of an identity field, or the text it is."""
    if isinstance(value, Mapping):
        return _text(value.get("displayName"))
    return _text(value)


def seen_of(item: Mapping[str, object]) -> Seen:
    """The counterpart a batch entry holds, its fields read as text."""
    held = item.get("fields")
    fields = held if isinstance(held, Mapping) else {}
    return Seen(
        ExternalName(f"{PREFIX}{item.get('id')}"),
        _text(fields.get("System.WorkItemType")),
        _text(fields.get("System.Title")),
        _text(fields.get("System.Description")),
        _text(fields.get("System.State")),
        _text(fields.get("System.Tags")),
        _text(fields.get("System.AreaPath")),
        _who(fields.get("System.ChangedBy")),
        _text(fields.get("System.ChangedDate")),
    )


def _post(access: TrackerAccess, path: str, document: Mapping[str, object]) -> AzureRequest:
    """The POST of a JSON document to the work item tracking api of the project."""
    url = f"{HOST}/{access.organization}/{access.project}/_apis/wit/{path}?{API}"
    return AzureRequest("POST", url, (), document)


def _listed(send: Send, access: TrackerAccess, area: str) -> list[int]:
    """The id of every work item under the area."""
    quoted = area.replace("'", "''")
    query = f"SELECT [System.Id] FROM WorkItems WHERE [System.AreaPath] UNDER '{quoted}'"
    request = _post(access, "wiql", {"query": query})
    listed = read(request, send(request)).get("workItems")
    entries = listed if isinstance(listed, list) else []
    return [each["id"] for each in entries if isinstance(each, dict) and "id" in each]


def read_by(send: Send, access: TrackerAccess) -> ReadCounterparts:
    """The callable that reads every counterpart under an area through send.

    A WIQL POST lists the ids under the area, then a batch POST of at most 200 reads their
    fields. Raises TokenRefusedError on 401 or 203, TrackerError on any other failure.
    """

    def read_all(area: str) -> tuple[Seen, ...]:
        found = _listed(send, access, area)
        seen: list[Seen] = []
        for start in range(0, len(found), BATCH):
            request = _post(
                access, "workitemsbatch", {"ids": found[start : start + BATCH], "fields": FIELDS}
            )
            got = read(request, send(request)).get("value")
            entries = got if isinstance(got, list) else []
            seen.extend(seen_of(each) for each in entries if isinstance(each, dict))
        return tuple(seen)

    return read_all
