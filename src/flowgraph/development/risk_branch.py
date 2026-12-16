"""The branch of a Risk closed with an answer: refused while it holds a change, dropped after.

The close writes the record of main alone and merges nothing (S-0327), so the branch of the Risk
and its worktree go once the write is committed, and the line says the sha of the last commit of
the branch, from which it can be made again. A step git refuses after the write leaves the Risk
closed and the branch as it was, said with that sha.
"""

from pathlib import Path

from flowgraph.development.commit import OpenGit, Said
from flowgraph.development.git import GitError
from flowgraph.development.way import LandError

DROPPED = "dropped branch {branch} at {sha}: git branch {branch} {sha} makes it again\n"


def check_branch_clean(named: str, record: Path, open_git: OpenGit) -> None:
    """Raise LandError when a branch of the Risk has no worktree, or its worktree holds a change.

    A change not committed, a file not tracked too, would be lost with the worktree. Nothing is
    written or removed; a record in no git work tree is not checked.
    """
    work_tree = open_git(record)
    if work_tree is None:
        return
    for branch in work_tree.find_branches(f"wi/{named}-*"):
        path = work_tree.find_worktree(branch)
        if path is None or not path.is_dir():
            raise LandError(
                f"{named} cannot be closed: {branch} has no worktree, and the Tasks it completed"
                f" are written there -- make it again with git worktree add PATH {branch}"
            )
        files = [] if (there := open_git(path)) is None else there.uncommitted_files()
        if files:
            raise LandError(
                f"{named} cannot be closed: the worktree of {branch} holds changes not committed:"
                f" {', '.join(files)} -- nothing is removed; commit each or take it back"
            )


def branch_dropped(named: str, said: Said, record: Path, open_git: OpenGit) -> Said:
    """What the close says once committed, with a line for each branch of the Risk dropped.

    Raises GitError naming the Risk closed, the branch kept and its sha when git refuses a step.
    """
    work_tree = open_git(record)
    if work_tree is None:
        return said
    lines = ""
    for branch in work_tree.find_branches(f"wi/{named}-*"):
        sha = work_tree.short_sha(branch)
        path = work_tree.find_worktree(branch)
        try:
            if path is not None:
                work_tree.landing.remove_worktree(path)
            work_tree.landing.delete_unmerged_branch(branch)
        except GitError as error:
            kept = f"{named} is closed, its branch {branch} is kept at {sha}"
            raise GitError(f"{error} -- {kept}") from error
        lines += DROPPED.format(branch=branch, sha=sha)
    return Said(said.out + lines, said.warning, said.status)
