"""The files changed and not committed in the checkout of main, read by a commit of a work item.

A commit made in the worktree of a work item names what the checkout of main holds uncommitted
(B-0049), so the read finds those files and never writes. A path git ignores is not listed, nor
a file under the directory of the record.
"""

from pathlib import Path

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import OpenGit
from flowgraph.development.named_files import outside_record


def dirty_checkout(record: Path, open_git: OpenGit) -> list[str]:
    """The files changed and not committed in the checkout of main, as paths from its top.

    The checkout is the work tree of the record when that is on main, else the work tree of main
    that the work tree of the record finds; the files a held merge staged are left out, as a
    landing holds one there (B-0248); [] when the record is in no work tree, no work tree is
    on main, or open_git opens none at the checkout.
    """
    work_tree = open_git(record)
    if work_tree is None:
        return []
    if work_tree.current_branch() == MAIN:
        checkout = work_tree
    else:
        home = work_tree.find_worktree(MAIN)
        checkout = None if home is None else open_git(home)
    if checkout is None:
        return []
    home_record = checkout.path / record.resolve().relative_to(work_tree.path.resolve())
    return outside_record(checkout.uncommitted_beside_merge(), home_record, checkout.path)
