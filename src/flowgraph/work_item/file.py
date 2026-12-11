"""The file of a work item in the record: one TOML file per item, named by its id, its Tasks inside.

A kind reads the files of its own prefix; a file of another prefix is left alone. A file whose id
is not its name is refused. The work item
and the primitives its file holds are built from each other in flowgraph.work_item.primitives.
"""

import tomllib
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import assert_never

from pydantic import ValidationError

from flowgraph.criterion import (
    CasesError,
    CommitError,
    ComparisonError,
    CriterionError,
    DecisionError,
    EmptyPartError,
    FailingTestError,
    InvariantsError,
)
from flowgraph.held import NoOffsetError, task_row, write_checked
from flowgraph.held.criterion_file import AnswerFile, ChosenFile
from flowgraph.held.file_refusal import file_refusal
from flowgraph.parent import FeatureIdError, RealizesError
from flowgraph.record import ITEMS
from flowgraph.record.parse_memo import Parse
from flowgraph.relation import RelationError
from flowgraph.task import (
    GuardError,
    NoTaskError,
    TaskIdError,
    TaskInProgressError,
    TaskNotFoundError,
)
from flowgraph.work_item.agent import AgentError
from flowgraph.work_item.external_name import held_external_name_or_none
from flowgraph.work_item.held_file import (
    HELD_ITEM,
    BlockedItemFile,
    CompletedItemFile,
    HeldItemFile,
    ItemFile,
    RemovedItemFile,
    StartedItemFile,
    agent_held,
    block_held,
    commit_held,
    completed_held,
    reason_held,
    started_held,
    superseded_held,
    verified_held,
)
from flowgraph.work_item.id import (
    Kind,
    WorkItemId,
    WorkItemIdError,
    parse_work_item_id,
    work_item_id_text,
)
from flowgraph.work_item.model import (
    WorkItemFileError,
    WorkItemMismatchError,
    WorkItemNotFoundError,
    WorkItemState,
)
from flowgraph.work_item.primitives import item_held, item_primitives
from flowgraph.work_item.views import WorkItemRow


def _read_file(path: Path, kind: Kind, parse: Parse) -> HeldItemFile:
    """The content of one file of a work item of that kind; raises WorkItemFileError naming it.

    A key or a state the model does not take is refused in one line, the first such error; a time
    with no offset is refused so.
    """
    try:
        return HELD_ITEM.validate_python(parse(path.read_text(encoding="utf-8")))
    except ValidationError as error:
        raise WorkItemFileError(
            f"{path} holds no {kind.noun}: {file_refusal(error, tagged=True)}"
        ) from error
    except (tomllib.TOMLDecodeError, NoOffsetError) as error:
        raise WorkItemFileError(f"{path} holds no {kind.noun}: {error}") from error


def read_named(path: Path, kind: Kind, parse: Parse = tomllib.loads) -> HeldItemFile:
    """The content of one file of a work item, whose id is the stem of its name.

    Raises WorkItemFileError naming the file and the two ids when the id it holds is another,
    once the file validated.
    """
    held = _read_file(path, kind, parse)
    if held.id != path.stem:
        raise WorkItemFileError(
            f"{path} holds no {kind.noun}: its id is {held.id}, not {path.stem}"
        )
    if (
        isinstance(held, CompletedItemFile)
        and held.verified is not None
        and isinstance(held.criterion, AnswerFile | ChosenFile)
    ):
        raise WorkItemFileError(
            f"{path} holds no {kind.noun}: "
            "a Spike holds no answer of a closing: fgraph verify takes none"
        )
    return held


def files_of(record: Path, kind: Kind, parse: Parse = tomllib.loads) -> list[HeldItemFile]:
    """The content of every file of a work item of that kind in the record, in no order."""
    paths = (record / ITEMS).glob(f"{kind.prefix}-*.toml")
    return [read_named(path, kind, parse) for path in paths]


def work_item_path(record: Path, item_id: WorkItemId) -> Path:
    """The path of the file of the work item of that id in the record, whether or not it exists.

    The one place that says where a work item is kept: named by its id, under `items/`.
    """
    return record / ITEMS / f"{work_item_id_text(item_id)}.toml"


def held_path(record: Path, item_id: WorkItemId) -> Path:
    """The file of the work item of that id; raises WorkItemNotFoundError without one."""
    path = work_item_path(record, item_id)
    if not path.is_file():
        raise WorkItemNotFoundError(item_id)
    return path


def _removed_held(held: HeldItemFile) -> datetime | None:
    """The removed time a validated file holds; none for an item not removed."""
    match held:
        case RemovedItemFile():
            return held.removed
        case ItemFile() | StartedItemFile() | BlockedItemFile() | CompletedItemFile():
            return None
        case _ as unreachable:
            assert_never(unreachable)


def _answer_held(held: HeldItemFile) -> str:
    """The answer of the closing a validated file holds as a text; empty for none."""
    answer = verified_held(held)
    return "" if answer is None else answer.answer


def read_work_item_rows(
    record: Path, kind: Kind, parse: Parse = tomllib.loads
) -> list[WorkItemRow]:
    """Adapter: the rows of the work items of that kind in the record, by id, each with its Tasks.

    Raises WorkItemFileError naming the first file of the kind that does not hold one, or whose
    id is not its name.
    """
    rows = [
        WorkItemRow(
            held.id,
            held.title,
            held.state,
            commit_held(held),
            reason_held(held),
            held.parent,
            realizes=held.realizes,
            complexity=held.complexity or "",
            created=held.created,
            started=started_held(held),
            agent=agent_held(held),
            block_reason=block_held(held)[0],
            waiting_on=block_held(held)[1],
            completed=completed_held(held),
            removed=_removed_held(held),
            tasks=[task_row(task) for task in held.tasks],
            depends_on=held.depends_on,
            filed_during=held.filed_during,
            superseded_by=superseded_held(held),
            amends=held.amends,
            verified=_answer_held(held),
            about=held.about,
            external_name=held_external_name_or_none(held.external_name),
        )
        for held in files_of(record, kind, parse)
    ]
    return sorted(rows, key=lambda row: parse_work_item_id(kind, row.id).number)


def read_work_item(
    record: Path, item_id: WorkItemId, kinds: Sequence[Kind] = (), parse: Parse = tomllib.loads
) -> WorkItemState:
    """Adapter: the work item of that id in the record, whole.

    The ids it depends on are read as those of its own kind or of the kinds given. Raises
    WorkItemNotFoundError when the record holds no such item and WorkItemFileError when its file
    does not hold one, as when a started, blocked or completed file holds no Task, when it holds
    more than one started Task, the criterion of another
    kind, a commit that is no sha, an agent that is none, an id it depends on that is of no kind,
    a progress line that names no Task of it, a blank title or reason, or an id that is not the
    name of its file.
    """
    path = held_path(record, item_id)
    held = read_named(path, item_id.kind, parse)
    try:
        return item_held(held, item_id.kind, kinds)
    except (
        AgentError,
        NoTaskError,
        TaskInProgressError,
        CriterionError,
        CasesError,
        InvariantsError,
        DecisionError,
        FeatureIdError,
        RealizesError,
        CommitError,
        WorkItemIdError,
        RelationError,
        EmptyPartError,
        FailingTestError,
        ComparisonError,
        GuardError,
        TaskIdError,
        TaskNotFoundError,
    ) as error:
        raise WorkItemFileError(f"{path} holds no {item_id.kind.noun}: {error}") from error


def write_work_item(record: Path, item: WorkItemState, kinds: Sequence[Kind] = ()) -> None:
    """Adapter: write the work item as its one file in the record.

    The item is written beside its file and read back before it replaces it, the ids it depends
    on as those of its own kind or of the kinds given. Raises
    WorkItemMismatchError naming the file when the item read back differs; the file is then as
    it was before.
    """
    kind = item.id.kind
    path = work_item_path(record, item.id)
    write_checked(
        path,
        item_primitives(item),
        lambda beside: item_held(_read_file(beside, kind, tomllib.loads), kind, kinds) == item,
        WorkItemMismatchError(f"{path}: the {kind.noun} written reads back different"),
    )
