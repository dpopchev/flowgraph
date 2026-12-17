"""The scope of a branch: the work item it owns, and the store that saves that work item alone.

The branch `wi/<id>-<slug>` is the branch of the work item of that id. In a work tree on it
fgraph writes the file of that work item and no other file of the record; on any other branch
it leaves the Tasks of a started work item to the worktree of that work item.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import assert_never

from flowgraph.development.commit import OpenGit, kept_in
from flowgraph.feature import FeatureState
from flowgraph.item.commands import parse_work_item_id_of_any_kind
from flowgraph.parent import feature_id_text
from flowgraph.record import Settings
from flowgraph.store.queue import Queue
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.term import Term
from flowgraph.work_item import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemId,
    WorkItemIdError,
    WorkItemNotFoundError,
    WorkItemState,
    work_item_id_text,
)

# The name of the branch of a work item: `wi/`, its id, `-` and its slug.
OWNED = re.compile(r"wi/([A-Z]+-\d+)-.+")

# The refusal of a Task's write off its worktree: the id of the work item, then the path of it.
WRITTEN_IN_WORKTREE = "{} is started: its Tasks are written in its worktree, {}"

# The words a refusal of a new work item adds: the finding goes to the coordinator.
HAND_BACK = (
    "; put the finding in your hand-back and the coordinator files it on main"
    " with fgraph add --filed-during {}"
)


@dataclass(frozen=True)
class Scope:
    """A branch a work item owns, and that work item."""

    branch: str
    owner: WorkItemId


# The scope of the branch a write is made on, or None when no work item owns that branch.
FindScope = Callable[[], Scope | None]

# The worktree the branch of that work item is checked out in, or None when it has none.
FindItemWorktree = Callable[[WorkItemId], Path | None]


class NotOnMainError(Exception):
    """A work item started in a work tree that is not on main; names where it starts."""


class OutOfScopeError(Exception):
    """A write on the branch of a work item to another file of the record; names the owner."""


def scope_of(branch: str) -> Scope | None:
    """The scope of the branch: None unless it is named `wi/<id>-<slug>` for a work item id."""
    named = OWNED.fullmatch(branch)
    if named is None:
        return None
    try:
        owner = parse_work_item_id_of_any_kind(named.group(1), HELD_KINDS)
    except WorkItemIdError:
        return None
    return Scope(branch, owner)


def scope_in(record: Path, open_git: OpenGit) -> Scope | None:
    """The scope of the branch the work tree that keeps the record is on; None when none does."""
    work_tree = kept_in(record, open_git)
    return None if work_tree is None else scope_of(work_tree.current_branch())


def _alone(scope: Scope) -> str:
    """What a refusal says of the scope: its branch and the one work item it writes."""
    return f"the branch {scope.branch} writes {work_item_id_text(scope.owner)} alone"


def worktree_of_item(record: Path, open_git: OpenGit, item_id: WorkItemId) -> Path | None:
    """The worktree a branch `wi/<id>-*` of the work item is checked out in; None without one.

    A record outside a git work tree has none, and neither has a record git ignores.
    """
    work_tree = kept_in(record, open_git)
    if work_tree is None:
        return None
    branches = work_tree.find_branches(f"wi/{work_item_id_text(item_id)}-*")
    found = [work_tree.find_worktree(branch) for branch in branches]
    return next((path for path in found if path is not None), None)


def _is_started(item: WorkItemState) -> bool:
    """True for a started work item, and for a blocked one, which is started still."""
    match item:
        case StartedWorkItem() | BlockedWorkItem():
            return True
        case WorkItem() | CompletedWorkItem() | RemovedWorkItem():
            return False
        case _ as unreachable:
            assert_never(unreachable)


def _is_new(store: Store, item_id: WorkItemId) -> bool:
    """True when the record holds no work item of that id."""
    try:
        store.load_work_item(item_id)
    except WorkItemNotFoundError:
        return True
    return False


def within(store: Store, find_scope: FindScope, find_worktree: FindItemWorktree) -> Store:
    """The store that saves within the scope found when it saves; its reads are as they were.

    On the branch of a work item a save of another work item, of the queue, of a Feature, of a
    term (refused as amended when the record holds it with another meaning, as related when it
    holds it, else as added), a term removed or the
    settings raises OutOfScopeError and writes nothing. On any other branch so
    does a Task write of a started work item that has a worktree: the save of a started work
    item that was started already. The scope and the worktree are asked for only at a save.
    """

    def save_work_item(item: WorkItemState) -> None:
        scope = find_scope()
        named = work_item_id_text(item.id)
        if scope is not None and item.id != scope.owner:
            hand_back = HAND_BACK.format(work_item_id_text(scope.owner))
            suffix = hand_back if _is_new(store, item.id) else ""
            raise OutOfScopeError(f"{named} is not written here: {_alone(scope)}{suffix}")
        if scope is None and _is_started(item) and _is_started(store.load_work_item(item.id)):
            worktree = find_worktree(item.id)
            if worktree is not None:
                raise OutOfScopeError(WRITTEN_IN_WORKTREE.format(named, worktree))
        store.save_work_item(item)

    def save_queue(queue: Queue) -> None:
        scope = find_scope()
        if scope is not None:
            raise OutOfScopeError(f"the Backlog is not reordered here: {_alone(scope)}")
        store.save_queue(queue)

    def save_feature(feature: FeatureState) -> None:
        scope = find_scope()
        if scope is not None:
            named = feature_id_text(feature.id)
            raise OutOfScopeError(f"{named} is not written here: {_alone(scope)}")
        store.features.save_feature(feature)

    def save_term(term: Term) -> None:
        scope = find_scope()
        if scope is not None:
            held = term.name in store.terms.find_term_names()
            changed = held and store.terms.load_term(term.name).meaning != term.meaning
            sided = held and store.terms.load_term(term.name).side is not term.side
            kept = held and store.terms.load_term(term.name).category is not term.category
            what = (
                "amended"
                if changed
                else "put on a side"
                if sided
                else "given a category"
                if kept
                else "related"
                if held
                else "added"
            )
            raise OutOfScopeError(f"{term.name} is not {what} here: {_alone(scope)}")
        store.terms.save_term(term)

    def delete_term(name: str) -> None:
        scope = find_scope()
        if scope is not None:
            raise OutOfScopeError(f"{name} is not removed here: {_alone(scope)}")
        store.terms.delete_term(name)

    def save_settings(settings: Settings) -> None:
        scope = find_scope()
        if scope is not None:
            raise OutOfScopeError(f"the configuration is not set here: {_alone(scope)}")
        store.save_settings(settings)

    features = replace(store.features, save_feature=save_feature)
    terms = replace(store.terms, save_term=save_term, delete_term=delete_term)
    return replace(
        store,
        save_work_item=save_work_item,
        save_queue=save_queue,
        features=features,
        terms=terms,
        save_settings=save_settings,
    )
