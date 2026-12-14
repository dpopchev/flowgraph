"""The title of a Task that opens with a verb naming no change: Handle, Update or Work on.

The title of a Task names its change by an action verb; the result is written once, in its
expected output. A title opening with one of these verbs is told on stderr, and no other.
"""

VERBS = ("Handle", "Update", "Work on")
LINE = (
    "fgraph: warning: {task}: the title opens with {verb}, which names no change: "
    "write the verb of the change in its place, as Add or Change\n"
)


def title_verb_warning(kind: str, title: str, out: str) -> str:
    """The line of a Task whose title opens with Handle, Update or Work on; "" for none.

    The Task's ID is read from the added line of out, so a title of an add that wrote no such
    line, or of another kind, gets no line.
    """
    if kind != "task":
        return ""
    added = next((line for line in out.splitlines() if line.startswith("added ")), None)
    if added is None:
        return ""
    task = added.removeprefix("added ").split()[0]
    verb = next((verb for verb in VERBS if title.startswith(f"{verb} ")), None)
    return "" if verb is None else LINE.format(task=task, verb=verb)
