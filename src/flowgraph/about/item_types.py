"""The types a work item changed, read from git at the commits of its Tasks (S-0329).

Nothing is stored: the sources of the commits are read in one go and compared by `changed_types`.
"""

from pathlib import Path

from flowgraph.about.changed import Changed, changed_types
from flowgraph.development.commit import OpenGit
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemDetail


def item_types(
    detail: WorkItemDetail, store: Store, directory: Path, open_git: OpenGit
) -> Changed | None:
    """The types the commits of the work item changed, as the net of them, under their terms.

    The commits are those of its Tasks, the commit of the work item only where no Task has one.
    None when it has no commit or the directory is in no git work tree. Git is asked once.
    """
    commits = [task.commit for task in detail.tasks if task.commit] or (
        [detail.commit] if detail.commit else []
    )
    work_tree = open_git(directory) if commits else None
    if work_tree is None:
        return None
    names = store.terms.find_term_names()
    held = {name: store.terms.load_term(name).part_of for name in names}
    return changed_types(work_tree.sources_of(commits), names, held)
