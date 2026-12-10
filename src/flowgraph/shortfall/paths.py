"""The governed paths of the live standing lines that no longer exist: a view that writes nothing.

A path is gone when the disk holds no file or folder of that name, a trailing / ignored. The disk
is asked through Exists, injected by the shell, so the finds are pure.
"""

from collections.abc import Callable, Iterable

from flowgraph.across.knowledge_list import KnowledgeEntry, listed_knowledge
from flowgraph.shortfall.model import Finding
from flowgraph.store.store import Store

# A path from the top of the work tree of the record: True when a file or a folder has that name.
Exists = Callable[[str], bool]


def paths_gone(entries: Iterable[KnowledgeEntry], exists: Exists) -> list[Finding]:
    """One finding per governed path the disk lacks, by the ref of its line, in the order given.

    A path named twice in one line is found once; the disk is asked for the path without its
    trailing /.
    """
    found: list[Finding] = []
    for entry in entries:
        for path in dict.fromkeys(entry.governs):
            if not exists(path.rstrip("/")):
                found.append(Finding(entry.ref, None, path))
    return found


def lines_path_gone(store: Store, exists: Exists) -> list[Finding]:
    """The live standing lines whose governed path is gone, whatever the bucket of their item."""
    entries = listed_knowledge(None, None, store, live=True, mark="standing")
    return paths_gone(entries, exists)
