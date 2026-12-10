"""The path a gone governed path moved to, followed through the renames git records: a pure map.

A chain of renames ends at the path no rename leaves; a cycle has no end and moves nothing.
"""

from collections.abc import Mapping

from flowgraph.shortfall.paths import Exists


def moved_to(renames: Mapping[str, str], path: str, exists: Exists) -> str | None:
    """The end of the chain of renames from the path, when the disk holds it and it is not the path.

    A chain that comes back to a path it passed is a cycle and gives None.
    """
    seen = {path}
    end = path
    while end in renames:
        end = renames[end]
        if end in seen:
            return None
        seen.add(end)
    if end != path and exists(end):
        return end
    return None
