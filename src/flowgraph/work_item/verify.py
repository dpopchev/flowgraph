"""The verify command of a work item: it loads the completed item, answers its closing, saves it.

A no moves nothing backwards: the work item stays completed and is saved alone by
`verify_work_item_no`; the Bug in Backlog that amends it, built as `fgraph add bug` builds one, is
added by `add_bug_of_no`, which `reacted` of flowgraph.command.react runs in the same write.
"""

from collections.abc import Callable
from datetime import datetime
from typing import assert_never

from flowgraph.criterion import (
    Answer,
    AnsweredHazard,
    Cases,
    Chosen,
    Commit,
    Comparison,
    Defect,
    Failing,
    Hazard,
    Hypothesis,
    Invariants,
    Reply,
    Reproduced,
    Scenario,
    evidence_text,
    make_defect,
    make_failing,
    make_reproduced,
)
from flowgraph.parent import Parent
from flowgraph.record import Now
from flowgraph.work_item.commands import add_work_item
from flowgraph.work_item.id import Kind, WorkItemId, work_item_id_text
from flowgraph.work_item.model import CompletedWorkItem
from flowgraph.work_item.moves import verified_work_item
from flowgraph.work_item.ports import FindWorkItemRows, LoadWorkItem, SaveWorkItem
from flowgraph.work_item.verification import TAKES, NotVerifiableError

# The parent the Bug a no files is added under, from the parent of the work item it amends.
JoinParent = Callable[[Parent], Parent]


def verify_work_item(
    *,
    item_id: WorkItemId,
    text: str,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    now: Now,
) -> None:
    """Keep the answer yes of the closing of the work item of that id, with the text the run of
    its criterion printed and the time now, and save it whole.

    Raises WorkItemNotFoundError when the record holds no such item, NotVerifiableError when it
    is not completed or is a Spike, VerifiedAlreadyError when it holds an answer already and
    EmptyPartError when the text is blank; nothing is saved.
    """
    save_work_item(verified_work_item(load_work_item(item_id), text, now()))


def _expected_of(item: CompletedWorkItem) -> str:
    """What the Bug a no files expects: the Then of a Story or an Upkeep, the invariants of a
    Then stated in invariants or its cases as `input => output`, one a line, the expected of a Bug.

    Raises NotVerifiableError for a Spike or a Risk, which take no answer of a closing.
    """
    match item.criterion:
        case Scenario():
            return item.criterion.then
        case Invariants():
            return "\n".join(item.criterion.invariants)
        case Cases():
            return "\n".join(f"{each.input} => {each.output}" for each in item.criterion.cases)
        case Defect() | Reproduced() | Failing():
            return item.criterion.expected
        case Hypothesis() | Answer() | Comparison() | Chosen():
            raise NotVerifiableError(f"{work_item_id_text(item.id)} is a Spike: {TAKES}")
        case Hazard() | AnsweredHazard():
            raise NotVerifiableError(f"{work_item_id_text(item.id)} is a Risk: {TAKES}")
        case _ as unreachable:
            assert_never(unreachable)


def _bug_criterion(item: CompletedWorkItem, text: str) -> Defect | Reproduced | Failing:
    """The criterion of the Bug a no on the item files: what the no observed, with its steps and
    what it was seen on when the item holds a commit, its steps the When of a Story or Upkeep, of a
    Story stated in invariants or cases, the steps of a Bug, seen on its commit, a Bug with a test
    keeps its test; else what it expected alone, a Defect.

    Raises NotVerifiableError for a Spike, which takes no answer of a closing.
    """
    match item.criterion, item.commit:
        case Scenario() as criterion, Commit() as commit:
            return make_reproduced(text, criterion.then, criterion.when, evidence_text(commit))
        case (Invariants() | Cases()) as criterion, Commit() as commit:
            return make_reproduced(text, _expected_of(item), criterion.when, evidence_text(commit))
        case Reproduced() as criterion, Commit() as commit:
            return make_reproduced(text, criterion.expected, criterion.steps, evidence_text(commit))
        case Failing() as criterion, Commit() as commit:
            return make_failing(text, criterion.expected, criterion.test, evidence_text(commit))
        case _:
            return make_defect(text, _expected_of(item))


def verify_work_item_no(
    *,
    item_id: WorkItemId,
    text: str,
    load_work_item: LoadWorkItem,
    save_work_item: SaveWorkItem,
    now: Now,
) -> CompletedWorkItem:
    """Keep the answer no of the closing of the work item of that id, save it whole and alone;
    the work item as saved.

    It stays completed. Raises the refusals of the answer yes, and NotVerifiableError for a Spike,
    before anything is saved; the Bug the no files is added by `add_bug_of_no`.
    """
    verified = verified_work_item(load_work_item(item_id), text, now(), Reply.NO)
    _bug_criterion(verified, text)
    save_work_item(verified)
    return verified


def add_bug_of_no(
    *,
    item: CompletedWorkItem,
    text: str,
    on: datetime,
    bug: Kind,
    find_bug_rows: FindWorkItemRows,
    join: JoinParent,
    save_work_item: SaveWorkItem,
) -> WorkItemId:
    """Add the Bug the answer no on that completed work item files; the id of that Bug.

    The Bug, of the kind given, takes the next id among the rows of its kind; it amends the work
    item, observes the text and expects what the work item expected, under the parent join gives.
    """
    named = work_item_id_text(item.id)
    return add_work_item(
        kind=bug,
        title=f"No at the verify of {named}: {item.title}",
        criterion=_bug_criterion(item, text),
        description="",
        find_work_item_rows=find_bug_rows,
        save_work_item=save_work_item,
        now=lambda: on,
        parent=join(item.parent),
        amends=item.id,
    )
