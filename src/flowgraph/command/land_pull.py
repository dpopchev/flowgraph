"""The landing through a pull request in the tracker: the pull request opened, then waited for.

Under `[development] merge = "pull-request"` with the tracker set, the merge of the pull request
in the tracker is the approval (S-0282#1): the first landing publishes the branch and opens its
pull request, linked to the counterpart of the work item, and the work item stays in progress.
Without a tracker, the branch is published and the command that opens it is named
(`flowgraph.development.delivery`).
"""

from flowgraph.command.land_checks import Landing
from flowgraph.development import delivery
from flowgraph.development.branch import MAIN
from flowgraph.development.git_command import GitError
from flowgraph.development.way import LandError
from flowgraph.record.tracker import Tracker
from flowgraph.tracker.port import (
    ExternalName,
    OpenTracker,
    PullRequestAsked,
    TokenRefusedError,
)
from flowgraph.tracker.push import token_refused, tracker_access
from flowgraph.tracker.repository import repository_of
from flowgraph.tracker.token import read_token
from flowgraph.work_item import WorkItemId, work_item_id_text

# What a landing that opened its pull request, or found it open, says of the work item.
WAITS = (
    "{id} is not completed: it waits for the merge of its pull request"
    " -- run fgraph land {id} again once it is merged\n"
)


def _linked(text: str, name: str | None) -> ExternalName:
    """The external name the pull request is linked to; raises LandError when there is none."""
    if name is None:
        raise LandError(
            f"{text} cannot land through a pull request: it has no counterpart in the tracker"
            f" -- run fgraph tracker push first"
        )
    return ExternalName(name)


def _published(text: str, branch: str, landing: Landing) -> str:
    """Publish the branch to the remote main tracks; the name of that remote.

    Raises GitError saying the branch is not pushed and the work item is not landed.
    """
    try:
        return landing.work_tree.landing.publish(branch, MAIN)
    except GitError as error:
        raise GitError(f"{error} -- {branch} is not pushed, {text} is not landed") from error


def _opened(
    item_id: WorkItemId, branch: str, landing: Landing, tracker: Tracker, open_tracker: OpenTracker
) -> str:
    """Publish the branch and open its pull request in the tracker; the lines it says.

    The counterpart, the token, the tracker and the repository are read before the branch is
    published, so a refusal of any leaves it where it was. Raises LandError for a work item with
    no counterpart, ConfigError for a key of the tracker unset or a token file missing,
    TrackerError for a remote of no repository of Azure DevOps or a tracker that refuses, its
    token refused naming the key and the file, and GitError as _published.
    """
    text = work_item_id_text(item_id)
    item = landing.store.load_work_item(item_id)
    linked = _linked(text, item.external_name)
    port = open_tracker(tracker_access(tracker, read_token))
    repository = repository_of(landing.work_tree.landing.remote_url(MAIN))
    remote = _published(text, branch, landing)
    asked = PullRequestAsked(repository, branch, MAIN, f"{text} {item.title}", linked)
    try:
        active = port.open_pull_request(asked)
    except TokenRefusedError as refused:
        raise token_refused(refused, tracker) from refused
    return f"pushed {branch} to {remote}\nopened its pull request: {active.url}\n" + WAITS.format(
        id=text
    )


def requested(
    item_id: WorkItemId,
    branch: str,
    landing: Landing,
    tracker: Tracker,
    open_tracker: OpenTracker | None,
) -> str:
    """The lines of a landing through a pull request while main lacks the branch.

    With the tracker set and given, its pull request is opened (_opened); otherwise the branch
    is published and the command that opens it is named, as delivery.requested does.
    """
    if open_tracker is None or tracker.name is None:
        return delivery.requested(work_item_id_text(item_id), branch, landing.work_tree)
    return _opened(item_id, branch, landing, tracker, open_tracker)
