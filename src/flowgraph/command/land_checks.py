"""The checks of a landing and the tag it makes, at the merge or after the carry of its record.

Split from `flowgraph.command.land`, which takes the steps of a landing in order.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import partial

from flowgraph import work_item
from flowgraph.command.complete import completed_with
from flowgraph.criterion import Decision, make_commit
from flowgraph.development import delivery
from flowgraph.development.approval import release_held
from flowgraph.development.branch import MAIN
from flowgraph.development.commit import Said, WorkTree
from flowgraph.development.git_command import GitError
from flowgraph.development.release_tag import (
    landing_version,
    made_landing_tag,
    pushed_or_refused,
    release_landing,
    tags_landing,
)
from flowgraph.development.way import Check, LandError
from flowgraph.feature import CompletedFeature
from flowgraph.item.commands import ToBranch
from flowgraph.item.risk_complete import check_lands_mitigated
from flowgraph.parent import Standalone
from flowgraph.record import Config, Now
from flowgraph.store.store import Store
from flowgraph.work_item import WorkItemId, work_item_id_text

# The status of a landing whose tag or its push is refused after its completion.
NOT_TAGGED = 2

# A commit that stands for the merge commit while the complete is only checked.
UNMERGED = make_commit("0000000")


@dataclass(frozen=True)
class Landing:
    """What a landing works on: the store of the record, the clock and the git work tree."""

    store: Store
    now: Now
    work_tree: WorkTree


def check_not_closed(item_id: WorkItemId, store: Store) -> None:
    """Check that main holds the work item open, before its branch is looked for.

    Raises CompletedAlreadyError for one completed and RemovedAlreadyError for one removed, as
    every other move says them, so a branch left or gone changes nothing of what is said.
    """
    work_item.open_work_item(store.load_work_item(item_id))


def branch_to_land(item: str, found: Sequence[str]) -> str:
    """The one branch of the work item among those found; raises LandError for none or several."""
    if not found:
        raise LandError(f"{item} has no branch wi/{item}-* to land")
    if len(found) > 1:
        raise LandError(f"{item} has several branches to land: {', '.join(found)}")
    return found[0]


def feature_is_completed(
    item_id: WorkItemId, decision: Decision | None, landing: Landing
) -> CompletedFeature | None:
    """The Feature the completion of the work item completes as the merge brought it, if any.

    Raises the refusal of the complete when the work item cannot complete.
    """
    merged = landing.store.load_work_item(item_id)
    done = work_item.completed_work_item(merged, landing.now(), UNMERGED, decision)
    return completed_with(done, landing.store)


def check_completes(item_id: WorkItemId, decision: Decision | None, landing: Landing) -> None:
    """Check that the work item can complete as the merge held brought it; raises its refusal.

    The Feature it is under is read too, as its completion reads it after main has moved: one
    the record does not hold raises FeatureNotFoundError while the merge can still be dropped.
    """
    check_lands_mitigated(landing.store.load_work_item(item_id), decision)
    feature_is_completed(item_id, decision, landing)


def tag_asked(
    item_id: WorkItemId, decision: Decision | None, landing: Landing, config: Config
) -> bool:
    """Whether the landing tags main: under `delivery.tag` feature-close the completion that will
    complete a Feature, under close a work item standing alone too (`tags_landing`).

    Asked before the write that completes, since it reads the work item as the merge brought it.
    """
    closes = feature_is_completed(item_id, decision, landing) is not None
    alone = isinstance(landing.store.load_work_item(item_id).parent, Standalone)
    return tags_landing(config.delivery.tag, alone, closes)


def tag_made(item_id: WorkItemId, sha: str, landing: Landing, config: Config) -> str:
    """Tag main at the merge, for the landing of the work item at that commit, and push the tag
    under the push of the delivery; the lines it says. Raises GitError, saying the work item is
    merged and not completed, since the write that completes comes after it and a rerun resumes."""
    tag = partial(release_landing, item_id.kind, sha, landing.store, landing.work_tree.release)
    return delivery.tagged_at_merge(work_item_id_text(item_id), sha, partial(tag, config))


def tagged_after_carry(
    item_id: WorkItemId,
    sha: str,
    landing: Landing,
    config: Config,
    after_carry: bool,
    on_remote: bool,
) -> Said:
    """The tag of a landing on a main that takes pull requests alone, made once its record is
    carried (`after_carry`; no line otherwise): on the head of main, which the remote main holds
    (`on_remote`), then pushed.

    With the remote main lacking commits of main, as a record-pull-request left open or a carry
    refused leaves it, nothing is tagged: one line says the tag and the release that makes it.
    The work item is completed by then, so a refusal is answered and never raised: a tag git
    refuses to make names fgraph release, a push of it git refuses ends with the git push that
    brings it and keeps the line of the tag made; the error output ends there, with the status 2.
    """
    steps = landing.work_tree.release
    if not after_carry:
        return Said("")
    tag = landing_version(item_id.kind, landing.store, steps)
    release = f"run fgraph release --version {tag}{' --approved' if release_held(config) else ''}"
    if not on_remote:
        held = f"{tag} is not tagged: {MAIN} holds commits its remote lacks"
        return Said(f"{held} -- {release}\n")
    try:
        tag, at = made_landing_tag(item_id.kind, sha, landing.store, steps)
    except GitError as error:
        return Said("", f"fgraph: error: {error} -- {release}\n", NOT_TAGGED)
    pushed, refusal = pushed_or_refused(steps, tag, at, config)
    return Said(f"tagged {tag} at {at}\n{pushed}", refusal, NOT_TAGGED if refusal else 0)


def check_lands(completes: Check, passes: Check) -> None:
    """Check the merge held: the work item completes as it is brought, then the gate passes.

    The Tasks completed stay the first rule: a gate is not run for a work item that cannot
    complete. Raises the refusal of the first that fails.
    """
    completes()
    passes()


def without_branch(started: ToBranch | None) -> str:
    """What a removal refused adds of the next work item the landing started: it has no branch."""
    if started is None:
        return ""
    return f"; {work_item_id_text(started.item)} is started, its branch is not"
