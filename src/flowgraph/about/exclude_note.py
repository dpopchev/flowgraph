"""The line fgraph config set about.exclude adds for a path that names nothing yet (S-0402)."""

from collections.abc import Iterable

from flowgraph.development.commit import Said


def yet_note(name: str) -> str:
    """The line saying the path is set and is left out once a file or folder is there."""
    return f"{name} names no file or folder yet: it is left out once it is there\n"


def noted(names: Iterable[str], said: Said) -> Said:
    """The said of the set with one note line more for each path not there yet, in order."""
    return Said(said.out + "".join(yet_note(name) for name in names), said.warning, said.status)
