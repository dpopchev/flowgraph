"""The standing decisions that govern a file a landing changed, said after its run line (S-0330).

A file the landing changed is one that differs between main and the branch, read before the merge,
for after it the branch holds no difference. The decisions are read after the merge, with the lines
the work item noted on its branch, those of the landed work item itself left out.
"""

from collections.abc import Collection
from pathlib import Path

from flowgraph.across.knowledge_governed import governs_path
from flowgraph.across.knowledge_list import collected, live_entries, newest_first
from flowgraph.context.sentence import first_sentence
from flowgraph.development.commit import OpenGit, WorkTree
from flowgraph.knowledge.model import DECISION, STANDING, kind_name, mark_name
from flowgraph.store.store import Store


def changed_by(branch: str, work_tree: WorkTree, open_git: OpenGit) -> list[str]:
    """The files the commits of the branch changed since it left main, as paths from the top.

    Read in the worktree the branch is checked out in, through its own branch_files; empty when
    the branch is checked out in none. A file renamed on the branch is listed by its new path.
    """
    folder: Path | None = work_tree.find_worktree(branch)
    branch_tree = None if folder is None else open_git(folder)
    return [] if branch_tree is None else branch_tree.branch_files()


def governed_lines(changed: Collection[str], item: str, store: Store) -> str:
    """One line for each live standing decision and path it governs that reaches a changed file.

    As `governed: REF governs PATH, keep it or replace it: FIRST SENTENCE`, newest decision first,
    a folder a decision governs named as it was noted; the decisions of the item are left out, and
    the record is unread when no file changed.
    """
    if not changed:
        return ""
    standing = newest_first(
        live_entries(collected(store)), kind_name(DECISION), None, mark_name(STANDING)
    )
    return "".join(
        f"governed: {entry.ref} governs {path}, keep it or replace it: "
        f"{first_sentence(entry.text)}\n"
        for entry in standing
        if entry.item != item
        for path in entry.governs
        if any(governs_path(path, name) for name in changed)
    )
