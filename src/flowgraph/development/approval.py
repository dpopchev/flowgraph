"""Who approves a command: the approver keys of the configuration.

Under `[development] approver = developer` a landing waits for the developer, who tells fgraph by
the flag --approved of fgraph land; the flag is the word, and nothing of it is written in the
record. Under the merge pull-request with a tracker set, the merge of the pull request in the
tracker is the word instead. A release and a push of the tracker by a session are held by
`[delivery] approver` and `[tracker] approver`.
"""

from typing import assert_never

from flowgraph.item.id import parse_work_item_id_of_any_kind
from flowgraph.record import Config
from flowgraph.record.config import DELIVERY_APPROVER, DEVELOPMENT_APPROVER
from flowgraph.record.config_key import TRACKER_APPROVER
from flowgraph.record.layers import Approver, Merge, branched
from flowgraph.store.store import HELD_KINDS
from flowgraph.work_item import WorkItemIdError, work_item_id_text

# The refusal of a landing held for the developer, with the id of the work item in both places.
HELD = (
    "{id} cannot land: "
    + DEVELOPMENT_APPROVER
    + " = developer, the landing waits for the developer"
    " -- run fgraph land {id} --approved once the developer approves it"
)


class ApprovalError(Exception):
    """A landing held for the developer: names the work item and the key."""


def check_approved(item: str, approved: bool, config: Config) -> None:
    """Return when the landing of the item may go on; raise ApprovalError when it waits.

    Nothing is read from the record or from git: the flag, the development, the approver and the
    text of the item decide it, in that order. The development off and the trunk are left to the
    landing, which refuses them in its own words; a pull request with a tracker set is not held:
    under developer it waits for its merge there, which is the approval, and under agent it is
    approved and completed by the landing itself.
    """
    if approved:
        return
    if not branched(config.development):
        return
    if config.development.merge is Merge.PULL_REQUEST and config.tracker.name is not None:
        return
    match config.development.approver:
        case Approver.AGENT:
            return
        case Approver.DEVELOPER:
            pass
        case _ as unreachable:
            assert_never(unreachable)
    try:
        item_id = parse_work_item_id_of_any_kind(item, HELD_KINDS)
    except WorkItemIdError:
        return
    raise ApprovalError(HELD.format(id=work_item_id_text(item_id)))


# The refusal of a release held for the developer; no tool takes the flag.
HELD_RELEASE = (
    "fgraph release cannot tag: "
    + DELIVERY_APPROVER
    + " = developer, a release waits for the developer"
    " -- the developer runs it again with --approved on the command line, which no tool takes"
)


def release_held(config: Config) -> bool:
    """Whether a release that tags waits for --approved under that configuration."""
    return config.delivery.approver is Approver.DEVELOPER


def check_release_approved(approved: bool, tags: bool, config: Config) -> None:
    """Return when a release may go on; raise ApprovalError when it tags and waits.

    A plan, which tags nothing, is never held. Nothing is read from the record or from git: it is
    decided before the bump, the tag, the push and the install, by every way that tags.
    """
    if approved or not tags:
        return
    if release_held(config):
        raise ApprovalError(HELD_RELEASE)


# The refusal of a push of a session held for the developer.
HELD_PUSH = (
    "fgraph tracker push cannot push for a session: "
    + TRACKER_APPROVER
    + " = developer -- the developer runs fgraph tracker push on the command line"
)


def check_push_approved(by_session: bool, config: Config) -> None:
    """Raise ApprovalError when a session pushes and tracker.approver is developer.

    A push typed on the command line, by_session false, is never held.
    """
    if by_session and config.tracker.approver is Approver.DEVELOPER:
        raise ApprovalError(HELD_PUSH)
