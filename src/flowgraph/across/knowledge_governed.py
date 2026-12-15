"""The files a knowledge line governs: the paths a note keeps and the lines about reads for a path.

A path is kept from the top of the git work tree of the directory fgraph runs in, or as given
outside one. It is never checked against the disk: a governed file may be renamed or not yet
written. A line that governs a folder governs every path under it (governs_path).
"""

from collections.abc import Collection, Sequence
from datetime import UTC, tzinfo
from pathlib import Path

from flowgraph.across.knowledge_list import KnowledgeEntry, collected, newest_first
from flowgraph.across.knowledge_settled import settled
from flowgraph.criterion import said
from flowgraph.development.commit import OpenGit, WorkTree
from flowgraph.knowledge import mark_text, side_text, zoned_day
from flowgraph.store.store import Store


def placed(text: str, directory: Path, work_tree: WorkTree | None) -> str | None:
    """The path of the text from the directory, as a path from the top of the work tree.

    None outside a work tree and for a path that leads out of it.
    """
    if work_tree is None:
        return None
    try:
        return (directory / text).resolve().relative_to(work_tree.path.resolve()).as_posix()
    except ValueError:
        return None


def governs_asked(
    paths: Sequence[str] | None, directory: Path, open_git: OpenGit
) -> tuple[str, ...]:
    """The files a command asks a line to govern, each once, in order; empty when it names none.

    Each is a path from the top of the git work tree of the directory, or as given outside one.
    Raises EmptyPartError for a blank path; nothing is written.
    """
    work_tree = open_git(directory)
    return tuple(
        dict.fromkeys(
            placed(said("governs", path), directory, work_tree) or path for path in paths or ()
        )
    )


def governs_path(governed: str, path: str) -> bool:
    """True when the path is the governed path or lies under it, by whole segments.

    One trailing slash on either is ignored, so src/pkg and src/pkg/ govern alike and src/pkgx
    lies under neither.
    """
    folder = governed.rstrip("/")
    return path.rstrip("/") == folder or path.startswith(folder + "/")


def governed_by(entry: KnowledgeEntry, names: Collection[str | None]) -> bool:
    """True when the entry governs one of the names; a folder it governs reaches each path under."""
    return any(governs_path(each, name) for each in entry.governs for name in names if name)


def governing(
    text: str, directory: Path, store: Store, open_git: OpenGit, *, settled_only: bool = False
) -> list[KnowledgeEntry]:
    """The lines that govern the path the text names, as given or from the top, newest first.

    A line that governs a folder governs every path under it. With settled_only the live lines
    that are not open alone (B-0115#4); otherwise every line, so a file only an open line names
    is still known as a file.
    """
    named = {text, placed(text, directory, open_git(directory))}
    lines = settled(collected(store)) if settled_only else collected(store)
    return [entry for entry in newest_first(lines, None) if governed_by(entry, named)]


def governed_text(entries: Sequence[KnowledgeEntry], zone: tzinfo = UTC) -> str:
    """The lines under their heading, Governed by, each with its kind, day, ref and text, then mark.

    A line with no ref, the decision of a Spike, lists its item; its day is in the zone. Empty for
    none.
    """
    if not entries:
        return ""
    return "Governed by\n" + "".join(
        f"  {entry.kind}  {zoned_day(entry.noted, zone)}  {entry.ref or entry.item}  {entry.text}"
        f"{mark_text(entry.mark)}{side_text(entry.side)}\n"
        for entry in entries
    )
