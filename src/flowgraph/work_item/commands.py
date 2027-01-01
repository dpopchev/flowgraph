"""The commands of a work item: each loads it whole, moves it, saves it.

The row and the detail a view reads are in flowgraph.work_item.projection, the commands on a Task
of a work item in flowgraph.work_item.task_commands.
"""

from collections.abc import Iterable

from flowgraph.criterion import OpenCriterion
from flowgraph.knowledge import UNMARKED, KnowledgeKind, KnowledgeLine, Mark, make_knowledge_line
from flowgraph.parent import NO_CRITERION, STANDALONE, CriterionPlace, Parent, Realizes
from flowgraph.record import Now
from flowgraph.task import StateName
from flowgraph.work_item.agent import NO_AGENT, Handed
from flowgraph.work_item.amend import (
    Amendment,
    CheckMove,
    CheckRealizes,
    CheckSynced,
    amended_work_item,
)
from flowgraph.work_item.complexity import Complexity
from flowgraph.work_item.external_name import ExternalName
from flowgraph.work_item.handed import handed_started_work_item
from flowgraph.work_item.id import (
    Kind,
    WorkItemId,
    next_work_item_id,
    parse_work_item_id,
)
from flowgraph.work_item.model import make_work_item, noted_work_item
from flowgraph.work_item.moves import started_work_item
from flowgraph.work_item.ports import FindWorkItemRows, LoadWorkItem, SaveWorkItem
from flowgraph.work_item.removal import removed_work_item
from flowgraph.work_item.state import IN_PROGRESS, state_name


def add_work_item(
    *,
    kind: Kind,
    title: str,
    criterion: OpenCriterion,
    description: str,
    find_work_item_rows: FindWorkItemRows,
    save_work_item: SaveWorkItem,
    now: Now,
    parent: Parent = STANDALONE,
    depends_on: Iterable[WorkItemId] = (),
    filed_during: WorkItemId | None = None,
    amends: WorkItemId | None = None,
    about: tuple[str, ...] = (),
    complexity: Complexity | None = None,
    realizes: Realizes = NO_CRITERION,
    external_name: ExternalName | None = None,
) -> WorkItemId:
    """Add a work item of that kind to Backlog under its next free id and return that id.

    It stands alone unless a Feature is named as its parent, depends on the work items given,
    is filed during the one given, amends the one given, is about the terms given, carries the
    complexity given and realizes the criterion given, none by default. The rows
    found are those of the kind. Raises EmptyPartError when the title is blank, CriterionError
    when the criterion is not of the form the kind takes and RealizesError when it names a
    criterion and stands alone; nothing is saved.
    """
    taken = [parse_work_item_id(kind, row.id) for row in find_work_item_rows()]
    item_id = next_work_item_id(kind, taken)
    item = make_work_item(
        item_id,
        title,
        criterion,
        description,
        now(),
        parent,
        depends_on,
        filed_during,
        amends,
        about,
        complexity,
        realizes=realizes,
        external_name=external_name,
    )
    save_work_item(item)
    return item.id


def remove_work_item(
    *,
    item_id: WorkItemId,
    reason: str,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    now: Now,
    superseded_by: WorkItemId | None = None,
    line: KnowledgeLine | None = None,
) -> None:
    """Remove the work item in Backlog or InProgress of that id now, for the reason; save it whole.

    It names the work item that supersedes it when one is given, and keeps the line given. A
    started or a blocked one keeps its completed Tasks, and its other Tasks are removed with it.
    Raises
    WorkItemNotFoundError when the record holds no such item, EmptyPartError when the reason is
    blank with none named, CompletedAlreadyError when it is completed, RemovedAlreadyError when
    it is removed and RelationError when it names itself; nothing is saved.
    """
    save_work_item(removed_work_item(load_work_item(item_id), reason, now(), superseded_by, line))


def _synced_unasked(item_id: WorkItemId, state: StateName, parent: Parent) -> None:
    """The check of a caller that reads no main: it asks nothing."""


def amend_work_item(
    *,
    item_id: WorkItemId,
    amendment: Amendment,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    check_move: CheckMove,
    check_realizes: CheckRealizes,
    check_synced: CheckSynced = _synced_unasked,
    deviation: KnowledgeLine | None = None,
) -> None:
    """Rewrite the parts the amendment names of the work item of that id and save it whole.

    A parent named that is not the one it has is a move, checked through check_move before the
    save; a criterion named is checked through check_realizes after it, and for a started or
    blocked item through check_synced before. It is amended with its deviation, kept on it in the
    same save; a completed item takes its terms alone. Raises
    WorkItemNotFoundError when the record holds no such item, NoPartError when the
    amendment names no part, EmptyPartError when the title or a part of the criterion is blank,
    DeviationError when the deviation is missing or given for one in Backlog,
    StartedAlreadyError when a part of the Backlog alone is named for a started item,
    CompletedAlreadyError when it is completed and more than its terms is named, and the refusal
    of the check; nothing is saved.
    """
    was = load_work_item(item_id)
    amended = amended_work_item(was, amendment, deviation)
    if amended.parent != was.parent:
        check_move(item_id, was.parent, amended.parent)
    if isinstance(amendment.realizes, CriterionPlace) and state_name(was) in IN_PROGRESS:
        check_synced(item_id, state_name(was), amended.parent)
    if amendment.realizes is not None:
        check_realizes(amended.parent, amended.realizes)
    save_work_item(amended)


def start_work_item(
    *,
    item_id: WorkItemId,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    now: Now,
    agent: Handed = NO_AGENT,
) -> None:
    """Start the work item of that id now, handed to the agent when one is given, and save it.

    Raises WorkItemNotFoundError when the record holds no such item, NoTaskError when it has no
    Task, StartedAlreadyError when it is started and CompletedAlreadyError when it is completed;
    nothing is saved.
    """
    begun = started_work_item(load_work_item(item_id), now())
    save_work_item(handed_started_work_item(begun, agent))


def note_work_item(
    *,
    item_id: WorkItemId,
    kind: KnowledgeKind,
    text: str,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    now: Now,
    about: tuple[str, ...] = (),
    governs: tuple[str, ...] = (),
    mark: Mark = UNMARKED,
    supersedes: tuple[str, ...] = (),
    side: str = "",
) -> None:
    """Keep a line of that kind and text on the work item of that id, in any state, and save it.

    The line is about the terms given, governs the files given, carries the mark and the side
    given, keeps the refs of the lines it supersedes and goes after the lines the item keeps.
    Raises WorkItemNotFoundError when the record holds no such item and EmptyPartError when the
    text is blank; nothing is saved.
    """
    line = make_knowledge_line(kind, text, now(), about, governs, mark, supersedes, side)
    save_work_item(noted_work_item(load_work_item(item_id), line))
