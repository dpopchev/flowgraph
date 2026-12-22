"""The standing decisions that govern a file a landing changed, said after its run line (S-0330).

A file the landing changed is one that differs between main and the branch, read before the merge,
for after it the branch holds no difference. The decisions are read after the merge, with the lines
the work item noted on its branch, those of the landed work item itself left out.
"""

from collections.abc import Collection, Sequence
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
    the branch is checked out in none. A file it renamed is listed by both paths (B-0213).
    """
    folder: Path | None = work_tree.find_worktree(branch)
    branch_tree = None if folder is None else open_git(folder)
    return [] if branch_tree is None else branch_tree.branch_files()


SHOWN = 5


def paths_named(paths: Sequence[str]) -> str:
    """The paths of a line, the first five and then a count of the rest, as `a, b and 2 more`."""
    named = ", ".join(paths[:SHOWN])
    return named if len(paths) <= SHOWN else f"{named} and {len(paths) - SHOWN} more"


def governed_lines(changed: Collection[str], item: str, store: Store) -> str:
    """One line for each live standing decision that governs a changed file, with its paths.

    As `governed: REF governs PATHS, keep it or replace it: FIRST SENTENCE`, newest decision
    first. PATHS are those the decision governs that reach a changed file, each as it was noted
    (a folder once) and in the order noted, the first five and then `and N more`. The decisions
    of the item are left out, and the record is unread when no file changed.
    """
    if not changed:
        return ""
    standing = newest_first(
        live_entries(collected(store)), kind_name(DECISION), None, mark_name(STANDING)
    )
    lines = ""
    for entry in standing:
        reached = [p for p in entry.governs if any(governs_path(p, name) for name in changed)]
        if entry.item != item and reached:
            lines += (
                f"governed: {entry.ref} governs {paths_named(reached)}, "
                f"keep it or replace it: {first_sentence(entry.text)}\n"
            )
    return lines
