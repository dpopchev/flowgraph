"""Azure DevOps: the step of a counterpart, a read then a write of only what differs.

Pure but for the injected send; no message built here holds the token.
"""

from flowgraph.tracker.azure import (
    API,
    AzureRequest,
    PatchOp,
    Send,
    items,
    number,
    read,
)
from flowgraph.tracker.port import ExternalName, Step, StepCounterpart, TrackerAccess

# What a list of tags is joined and split on in Azure DevOps.
SEPARATOR = ";"


def _tags(text: object) -> list[str]:
    """The tags a System.Tags field holds, in order, blanks cut."""
    if not isinstance(text, str):
        return []
    return [tag for tag in (each.strip() for each in text.split(SEPARATOR)) if tag]


def tags_wanted(held: list[str], step: Step) -> list[str]:
    """The tags the counterpart carries after the step: the kind tag and the blocked tag as the
    step says, every other tag it holds kept in its place."""
    managed = {tag for tag in (step.kind_tag, step.blocked_tag) if tag is not None}
    kept = [tag for tag in held if tag not in managed]
    wanted = [step.kind_tag] if step.kind_tag is not None else []
    if step.blocked:
        wanted.append(step.blocked_tag)
    return [*kept, *(tag for tag in wanted if tag not in kept)]


def get_request(access: TrackerAccess, name: ExternalName) -> AzureRequest:
    """The GET that reads the counterpart; it carries no body."""
    return AzureRequest("GET", f"{items(access)}/{number(name)}?{API}", ())


def _write(access: TrackerAccess, name: ExternalName, ops: tuple[PatchOp, ...]) -> AzureRequest:
    """The PATCH that writes the fields of the counterpart."""
    return AzureRequest("PATCH", f"{items(access)}/{number(name)}?{API}", ops)


def stepped_by(send: Send, access: TrackerAccess) -> StepCounterpart:
    """The callable that brings a counterpart to its step through send.

    A GET reads the state and the tags; a PATCH of System.State and/or System.Tags follows only
    when they differ, the tags compared as a set. A counterpart in a state its bucket lists keeps
    it, its tags written. One in a state outside the step's, its accepted ones and those is left
    as it is: its state is returned and nothing is sent.
    """

    def step(each: Step) -> str | None:
        got = get_request(access, each.name)
        fields = read(got, send(got)).get("fields")
        held = fields if isinstance(fields, dict) else {}
        state = held.get("System.State")
        listed = state in each.read_as
        if each.accepted and not listed and state not in (each.state, *each.accepted):
            return str(state)
        tags = _tags(held.get("System.Tags"))
        wanted = tags_wanted(tags, each)
        ops: list[PatchOp] = []
        if state != each.state and not listed:
            ops.append(PatchOp("add", "/fields/System.State", each.state))
        if set(wanted) != set(tags):
            # An add of System.Tags merges into the tags held, keeping a tag left out;
            # a replace sets them.
            verb = "replace" if "System.Tags" in held else "add"
            ops.append(PatchOp(verb, "/fields/System.Tags", f"{SEPARATOR} ".join(wanted)))
        if ops:
            sent = _write(access, each.name, tuple(ops))
            read(sent, send(sent))
        return None

    return step
