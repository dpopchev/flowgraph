"""The paths about.exclude leaves out of fgraph about TERM --domains and fgraph shortfall (S-0402).

Each is a path from the repository root of a file or a folder; a folder covers every path below
it. Pure: the paths read are listed by the caller.
"""

from collections.abc import Iterable, Sequence


def is_excluded(path: str, exclude: Sequence[str]) -> bool:
    """Whether the path from the root is one of the excluded paths or lies below one."""
    return any(path == each or path.startswith(f"{each}/") for each in exclude)


def kept(paths: Iterable[str], exclude: Sequence[str]) -> list[str]:
    """The paths given that no excluded path covers, in the order given."""
    return [path for path in paths if not is_excluded(path, exclude)]
