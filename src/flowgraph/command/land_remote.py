"""The branch of a work item landed through a pull request, cut from the remote it was published to.

A landing through a pull request publishes the branch `wi/...` to the remote main tracks
(`flowgraph.command.land_pull`); once the work item is completed and its local branch removed,
the branch there is deleted too, where the remote holds no commit of it that main lacks. The
branch is safe to delete when it is at the last commit of the source branch the tracker holds for
the merged pull request, which is what a squash or a rebase of the host leaves out of main by
sha, or when main holds that commit, which is what a merge commit and a tracker that gives none
leave; a branch pushed to since the merge is neither, and stays. The deletion is one push that
names the sha it read, so a branch that moved between the read and the push is refused by git and
left. Only the branch of this very work item is ever deleted: main, the branch of the record and
the branch of another work item are not, whatever is handed to it. Nothing here changes the
status of the landing: every outcome is a line, the refusal of the remote on the error output
with the push to run by hand.
"""

from flowgraph.development.branch import MAIN
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.development.way import PullRequest, Way
from flowgraph.tracker.port import Completed
from flowgraph.tracker.port import PullRequest as Pull


def _push(remote: str, branch: str, tip: str) -> str:
    """The git push that deletes the branch where it is still at tip, to run by hand."""
    ref = f"refs/heads/{branch}"
    return f"git push {remote} --force-with-lease={ref}:{tip} :{ref}"


def _tip(work_tree: WorkTree, branch: str, fallback: str) -> str | None:
    """The sha of the branch on the remote read again after a refusal; the fallback when the
    remote cannot be read."""
    try:
        return work_tree.landing.remote_tip(branch, MAIN)
    except GitError:
        return fallback


def _refused(error: GitError, branch: str, remote: str, tip: str | None, now: str | None) -> Said:
    """The line of a read or a deletion git refused: nothing when the branch is gone now, left
    when it moved, else the warning with the push to run by hand.

    `tip` is what the first read gave, none when that read was what failed; `now` is the read
    made after the refusal, the tip again when that read failed too.
    """
    if tip is None:
        return Said("", f"fgraph: warning: {error} -- {branch} is not deleted from {remote}\n")
    if now is None:
        return Said("")
    if now != tip:
        return Said(f"left {branch} on {remote}: it moved while it was read\n")
    by_hand = f"{branch} stays on {remote}, delete it with: {_push(remote, branch, tip)}"
    return Said("", f"fgraph: warning: {error} -- {by_hand}\n")


def cut(way: Way, text: str, branch: str, pull: Pull | None, work_tree: WorkTree) -> Said:
    """The line that says what became of the branch of the work item on the remote: deleted, left
    or refused.

    Nothing, with nothing read, for a landing that is no pull request and for a name that is not
    a branch `wi/<text>-...` of this very work item; nothing for a branch gone from the remote
    already, as a host that deletes it at the merge leaves it. A branch that holds a commit main
    lacks, or moved between the read and the push, is left. A read or a deletion that git refuses
    is a warning with the push to run by hand. Never raises: the work item is completed by then.
    """
    if not isinstance(way, PullRequest) or not branch.startswith(f"wi/{text}-"):
        return Said("")
    steps = work_tree.landing
    remote, tip = "the remote", None
    try:
        remote, _ = steps.upstream(MAIN)
        tip = steps.remote_tip(branch, MAIN)
        if tip is None:
            return Said("")
        head = pull.source_commit if isinstance(pull, Completed) else ""
        if tip != head and not work_tree.holds_in(MAIN, tip):
            return Said(f"left {branch} on {remote}: it holds a commit {MAIN} lacks\n")
        steps.delete_remote(branch, MAIN, tip)
    except GitError as error:
        again = None if tip is None else _tip(work_tree, branch, tip)
        return _refused(error, branch, remote, tip, again)
    return Said(f"deleted {branch} from {remote}\n")
