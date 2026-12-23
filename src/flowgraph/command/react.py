"""The reactions to what a write of the record says happened, run at one boundary (F-0032).

A move saves its own aggregate alone and says in `Written.happened` what it did; reacted runs
what each of those values asks of another aggregate, in the same write and before its commit:
the completion of a work item completes its Feature when it is the last of it, else starts the
next work item of that Feature; the start of a Feature starts its first work item and the
removal of a Feature removes its work items in Backlog; a closing answered no files its Bug.
"""

from functools import partial
from typing import assert_never

from flowgraph import work_item
from flowgraph.bug import BUG
from flowgraph.command.block import next_after_unblock
from flowgraph.command.complete import completed_with
from flowgraph.command.next import NOT_STARTED, next_of, start_next
from flowgraph.command.remove import removed_under
from flowgraph.command.verify import bug_parent
from flowgraph.feature import CompletedFeature
from flowgraph.item.commands import MESSAGE, Written
from flowgraph.item.happened import (
    ClosingAnsweredNo,
    FeatureRemoved,
    FeatureStarted,
    FeatureUnblocked,
    WorkItemCompleted,
)
from flowgraph.item.moves import at_evidence
from flowgraph.parent import feature_id_text
from flowgraph.record import Config, Now
from flowgraph.risk import RISK
from flowgraph.store.store import Store
from flowgraph.work_item import CompletedWorkItem, WorkItemId, work_item_id_text
from flowgraph.work_item.handed import handed_started_work_item


def _feature_completed(
    written: Written, done: CompletedWorkItem, feature: CompletedFeature, store: Store
) -> Written:
    """Save the Feature its last work item completes; what the write then says.

    The Feature is named on a line of its own after the completion, at the same commit, and in
    the message beside it. A save refused puts every file of the record back as it was, the
    completed work item included, and the refusal is raised.
    """
    try:
        store.features.save_feature(feature)
    except Exception:
        store.restore_files()
        raise
    named = work_item_id_text(done.id)
    with_it = feature_id_text(feature.id)
    out = f"{written.out}completed {with_it}{at_evidence(done.commit)}\n"
    return Written(out, MESSAGE.format(f"complete {named} and {with_it}"), completes=feature.id)


def _started_after(
    written: Written, following: WorkItemId, lead: str, store: Store, now: Now, config: Config
) -> Written:
    """Start that next work item after the write; what the write then says.

    It is named on a line of its own and in the message beside the lead, with its branch; one
    that cannot start is named with why and the write stands as it is.
    """
    try:
        started = start_next(following, store, now, config)
    except NOT_STARTED as error:
        return Written(f"{written.out}not started: {error}\n", written.message)
    both = f"{lead} and start {work_item_id_text(following)}"
    return Written(written.out + started.out, MESSAGE.format(both), started.branch)


def _completion_reacted(
    written: Written, done: CompletedWorkItem, store: Store, now: Now, config: Config
) -> Written:
    """React to the completion of that work item; what the write then says.

    The last work item of a started Feature completes it. Else the next work item of its started
    Feature starts, named on a line of its own after the completion and in the message beside
    it, with the branch to check out at the commit of the write; one that cannot start is named
    on that line with why, and the completion stands as written. A work item standing alone, or
    under a Feature not started, starts none and leaves the write as it is.
    """
    feature = completed_with(done, store)
    if feature is not None:
        return _feature_completed(written, done, feature, store)
    if done.id.kind == RISK:
        return written
    following = next_of(done.id, store)
    if following is None:
        return written
    return _started_after(
        written, following, f"complete {work_item_id_text(done.id)}", store, now, config
    )


def _unblock_reacted(
    written: Written, unblocked: FeatureUnblocked, store: Store, now: Now, config: Config
) -> Written:
    """React to the unblock of that Feature; what the write then says.

    Its next work item starts when none of it is in progress, named on a line of its own after
    the unblock and in the message beside it, with the branch to check out at the commit of the
    write; one that cannot start is named on that line with why, and the unblock stands as
    written.
    """
    following = next_after_unblock(unblocked.feature, store)
    if following is None:
        return written
    lead = f"unblock {feature_id_text(unblocked.feature)}"
    return _started_after(written, following, lead, store, now, config)


def _first_started(started: FeatureStarted, store: Store) -> None:
    """Save the first work item a Feature starts with, started at that time.

    A failure puts every file of the record back, the Feature the move saved included, and is
    raised.
    """
    try:
        held = store.load_work_item(started.first)
        begun = work_item.started_work_item(held, started.on)
        store.save_work_item(handed_started_work_item(begun, started.agent))
    except Exception:
        store.restore_files()
        raise


def _removed_with_feature(removed: FeatureRemoved, store: Store) -> None:
    """Save each work item in Backlog of the Feature removed with it.

    A failure puts every file of the record back, the Feature the move saved included, and is
    raised.
    """
    try:
        for gone in removed_under(
            removed.feature, removed.reason, removed.on, removed.begun, store
        ):
            store.save_work_item(gone)
    except Exception:
        store.restore_files()
        raise


def _bug_filed(written: Written, answered: ClosingAnsweredNo, store: Store) -> Written:
    """Add the Bug the closing answered no files; what the write then says.

    The Bug is named on a line of its own after the answer and in the message beside it. A
    failure puts every file of the record back, the work item the move saved included, and is
    raised.
    """
    try:
        added = work_item.add_bug_of_no(
            item=answered.item,
            text=answered.text,
            on=answered.on,
            bug=BUG,
            find_bug_rows=partial(store.find_work_item_rows, BUG),
            join=partial(bug_parent, store),
            save_work_item=store.save_work_item,
        )
    except Exception:
        store.restore_files()
        raise
    named, bug = work_item_id_text(answered.item.id), work_item_id_text(added)
    return Written(
        f"{written.out}added {bug} amending {named}\n",
        MESSAGE.format(f"verify {named} no and add {bug}"),
    )


def reacted(written: Written, store: Store, now: Now, config: Config) -> Written:
    """React to each value the write says happened, in order; what the write then says.

    A write that says nothing happened is returned as it is. Raises the refusal of a save a
    reaction makes, every file of the record put back first.
    """
    for happened in written.happened:
        match happened:
            case WorkItemCompleted(item=done):
                written = _completion_reacted(written, done, store, now, config)
            case FeatureStarted() as started:
                _first_started(started, store)
            case FeatureRemoved() as removed:
                _removed_with_feature(removed, store)
            case FeatureUnblocked() as unblocked:
                written = _unblock_reacted(written, unblocked, store, now, config)
            case ClosingAnsweredNo() as answered:
                written = _bug_filed(written, answered, store)
            case _ as unreachable:
                assert_never(unreachable)
    return written
