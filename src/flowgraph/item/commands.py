"""An item of any kind, named by its id: the commands by id, run on the store of a record.

Each command reads the id, finds the kind it names and runs the work item command on the store;
a view returns the text fgraph writes, a write what it says and the message of its commit, and
each raises the refusal of the move. The moves of an item by its id are in flowgraph.item.moves.
"""

from dataclasses import dataclass
from functools import partial

from flowgraph import work_item
from flowgraph.criterion import OpenCriterion
from flowgraph.feature.move import check_move
from flowgraph.feature.realizes import check_realized, check_synced
from flowgraph.item.happened import Happened
from flowgraph.item.id import (
    ItemId,
    ItemIdError,
    kind_named,
    parse_amended_id,
    parse_item_id,
    parse_placed_id,
    parse_work_item_id_of_any_kind,
)
from flowgraph.knowledge import DECISION, KnowledgeLine, make_knowledge_line
from flowgraph.parent import NO_CRITERION, STANDALONE, FeatureId, Parent, Realizes
from flowgraph.record import Now
from flowgraph.status import BACKLOG, COMPLETED, STARTED, find_backlog, status_item
from flowgraph.store.queue import placed_text, reorder
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import task_id_text
from flowgraph.work_item import Complexity, Kind, WorkItemId, work_item_id_text
from flowgraph.work_item.external_name import ExternalName
from flowgraph.work_item.slug import Slug

# The ids of an item live in id.py and the listing of the status in flowgraph.status; both stay
# importable from here.
__all__ = [
    "BACKLOG",
    "COMPLETED",
    "STARTED",
    "ItemId",
    "ItemIdError",
    "kind_named",
    "parse_item_id",
    "parse_work_item_id_of_any_kind",
    "status_item",
]

# The message of the commit that holds a write, for what was written.
MESSAGE = "chore: {} in the record"


@dataclass(frozen=True)
class ToBranch:
    """The work item a start branches, and the slug of its branch."""

    item: WorkItemId
    slug: Slug


@dataclass(frozen=True)
class Written:
    """What a write of the record says, and the message of the commit that holds it.

    `out` is set by every write and printed by its command; `message` is read by the commit.
    `branch` names the branch to check out at that commit: set by the start of a work item only,
    read by the commit and by a landing. `completes` names the Feature the write completes: set
    by react of flowgraph.command.react when a completion completes its Feature, and read by no
    module of src (a landing asks completed_with itself to tag main). `unbranches` names the
    started work item a write removes, whose branch and worktree go once it is committed: set by
    the remove of a started or a blocked work item only, read by the remove of a started one.
    `also` names the files of the record, relative to it, committed too when git lists them
    uncommitted, though the write changed none: set by a set of the configuration only, read by
    the commit. `happened` is what the write did that another aggregate reacts to: set by a
    move, run by react before the commit.
    """

    out: str
    message: str
    branch: ToBranch | None = None
    completes: FeatureId | None = None
    unbranches: WorkItemId | None = None
    also: tuple[str, ...] = ()
    happened: tuple[Happened, ...] = ()


def reorder_item(item: str, before: str, store: Store) -> Written:
    """Put the work item or the Feature right before the other in the queue of the Backlog.

    Returns what the write says. Raises ItemIdError when a text is the id of neither,
    NotInBacklogError when one of the two is not in Backlog, SameItemError when they are one
    item and UnderFeatureError when one is under a Feature the other is not under; nothing is
    saved.
    """
    moved = parse_placed_id(item)
    other = parse_placed_id(before)
    reorder(
        item=moved,
        before=other,
        find_backlog=partial(find_backlog, store),
        load_queue=store.load_queue,
        save_queue=store.save_queue,
    )
    placed = f"{placed_text(moved)} before {placed_text(other)}"
    return Written(f"moved {placed}\n", MESSAGE.format(f"reorder {placed}"))


def add_item(
    kind: Kind,
    title: str,
    criterion: OpenCriterion,
    description: str,
    store: Store,
    now: Now,
    parent: Parent = STANDALONE,
    depends_on: tuple[WorkItemId, ...] = (),
    filed_during: WorkItemId | None = None,
    amends: WorkItemId | None = None,
    about: tuple[str, ...] = (),
    complexity: Complexity | None = None,
    realizes: Realizes = NO_CRITERION,
    external_name: ExternalName | None = None,
) -> Written:
    """Add a work item of that kind with its criterion; what the write says.

    It stands alone unless a Feature is given as its parent, depends on the work items given,
    is filed during the one given, amends the one given, is about the terms given, carries the
    complexity given and realizes the criterion of its Feature given, none by default. Raises
    EmptyPartError when the title is blank, CriterionError when the criterion is not of the
    form the kind takes and RealizesError when the criterion realized is not one of its Feature;
    nothing is saved.
    """
    check_realized(store.features.load_feature, parent, realizes)
    added = work_item.add_work_item(
        kind=kind,
        title=title,
        criterion=criterion,
        description=description,
        find_work_item_rows=partial(store.find_work_item_rows, kind),
        save_work_item=store.save_work_item,
        now=now,
        parent=parent,
        depends_on=depends_on,
        filed_during=filed_during,
        amends=amends,
        about=about,
        complexity=complexity,
        realizes=realizes,
        external_name=external_name,
    )
    text = work_item_id_text(added)
    return Written(f"added {text}\n", MESSAGE.format(f"add {text}"))


def amend_item(
    item: str, parts: work_item.Amendment, store: Store, deviation: KnowledgeLine | None = None
) -> Written:
    """Rewrite the parts named of the work item of that id; what the write says.

    A started work item is amended with its deviation, kept on it in the same save, its criterion
    only while its Feature here is as main holds it. A parent named puts it under that Feature
    or takes it out of one, in Backlog. Raises ItemIdError or the refusal of the amend.
    """
    item_id = parse_amended_id(item)
    work_item.amend_work_item(
        item_id=item_id,
        amendment=parts,
        deviation=deviation,
        load_work_item=store.load_work_item,
        save_work_item=store.save_work_item,
        check_move=partial(check_move, store.features.load_feature),
        check_realizes=partial(check_realized, store.features.load_feature),
        check_synced=partial(check_synced, store.features.load_feature, store.load_main_feature),
    )
    text = work_item_id_text(item_id)
    return Written(f"amended {text}\n", MESSAGE.format(f"amend {text}"))


def remove_item(
    item: str,
    reason: str,
    store: Store,
    now: Now,
    superseded_by: WorkItemId | None = None,
    about: tuple[str, ...] = (),
    governs: tuple[str, ...] = (),
) -> Written:
    """Remove the work item in Backlog or InProgress of that id for the reason; what it says.

    It names the work item that supersedes it when one is given. With terms or files given, the
    reason is kept too as a decision line about them, governing them, with no mark. A started or
    a blocked one is loaded where its Tasks are written, by load_written of the store when it has
    one, and the write names it to unbranch; the copy of main says started even when that one is
    blocked.
    Raises ItemIdError naming the Feature too when the text is the id of no kind, or the
    refusal of the remove.
    """
    item_id = parse_amended_id(item)
    started = work_item.state_name(store.load_work_item(item_id)) in work_item.IN_PROGRESS
    load = store.load_written if started and store.load_written else store.load_work_item
    on = now()
    line = make_knowledge_line(DECISION, reason, on, about, governs) if about or governs else None
    work_item.remove_work_item(
        item_id=item_id,
        reason=reason,
        load_work_item=load,
        save_work_item=store.save_work_item,
        now=lambda: on,
        superseded_by=superseded_by,
        line=line,
    )
    text = work_item_id_text(item_id)
    unbranches = item_id if started else None
    return Written(f"removed {text}\n", MESSAGE.format(f"remove {text}"), unbranches=unbranches)


def write_task(
    parent: str,
    title: str,
    expected_output: str,
    description: str,
    store: Store,
    now: Now,
    check: str | None = None,
    guard: bool = False,
) -> Written:
    """Write a Task for the work item named as parent, with its check when given; what it says.

    Its id is the next free one across every kind. Raises WorkItemIdError when the parent is the
    id of no kind, WorkItemNotFoundError when the record holds no such item,
    CompletedAlreadyError when it is completed, GuardError when a guard has no check and
    EmptyPartError when a part is blank; nothing is saved.
    """
    holder = parse_work_item_id_of_any_kind(parent, HELD_KINDS)
    written = work_item.add_task(
        parent=holder,
        title=title,
        expected_output=expected_output,
        description=description,
        load_work_item=store.load_work_item,
        find_task_ids=store.find_task_ids,
        save_work_item=store.save_work_item,
        now=now,
        check=check,
        guard=guard,
    )
    task = task_id_text(written)
    message = MESSAGE.format(f"add {task} of {work_item_id_text(holder)}")
    return Written(f"added {task} to {parent}\n", message)
