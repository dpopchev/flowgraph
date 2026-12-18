"""The readers of the code that hold docs/lifecycle.md to it: states, attributes and moves.

Nothing here is a table kept apart from the code: the states come from the union of an aggregate,
its attributes from the fields of its dataclasses and its legal moves from calling each move
function on a value of each state, so a state, a move or an attribute the code gains or loses
changes what is read.
"""

from collections.abc import Callable, Mapping
from dataclasses import MISSING, dataclass, fields
from datetime import datetime
from typing import Any, get_args

from flowgraph.bug import BUG
from flowgraph.criterion import (
    Reply,
    RiskAnswer,
    make_decision,
    make_hazard,
    make_scenario,
)
from flowgraph.criterion.evidence import NO_COMMIT
from flowgraph.feature.moves import (
    blocked_feature,
    completed_feature,
    removed_feature,
    started_feature,
    unblocked_feature,
)
from flowgraph.feature.state import FeatureState, make_feature, state_name
from flowgraph.parent import make_feature_id
from flowgraph.risk import RISK, make_risk_id
from flowgraph.spike import SPIKE
from flowgraph.story import STORY, make_story_id
from flowgraph.task import (
    Move,
    StateName,
    TaskState,
    make_task,
    make_task_id,
    task_state_name,
)
from flowgraph.task import blocked as task_blocked
from flowgraph.task import completed as task_completed
from flowgraph.task import removed as task_removed
from flowgraph.task import started as task_started
from flowgraph.task import unblocked as task_unblocked
from flowgraph.upkeep import UPKEEP
from flowgraph.work_item import (
    WorkItemState,
    append_task,
    blocked_work_item,
    completed_task,
    completed_work_item,
    make_work_item,
    removed_work_item,
    started_task,
    started_work_item,
    unblocked_work_item,
)
from flowgraph.work_item import state_name as work_item_state_name
from flowgraph.work_item.verification import Verdict

NOW = datetime(2026, 1, 1, 12, 0, 0)
REQUIRED = "required"
OPTIONAL = "optional"
ABSENT = "absent"
ID = "ID"
# The key of the criterion that `fgraph show --format json` fills for each form a kind takes.
FORM_KEYS = {
    "Scenario": "then",
    "Invariants": "invariants",
    "Cases": "cases",
    "Reproduced": "steps",
    "Failing": "test",
    "Hypothesis": "hypothesis",
    "Comparison": "options",
    "Hazard": "trigger",
}


@dataclass(frozen=True)
class Tried:
    """One move tried on a value of one state: where it went, or the refusal that answered."""

    source: StateName
    move: Move
    result: StateName | None
    refusal: str


def attribute_kinds(union: Any) -> dict[str, dict[StateName, str]]:
    """Each attribute of a union of states, with required, optional or absent in each state.

    The classes of the union stand in the order of StateName; the name has its underscores read as
    spaces. Required is a field with no default, optional one with a default, absent no field.
    """
    classes = dict(zip(StateName, get_args(union), strict=True))
    names = [f.name.replace("_", " ") for cls in classes.values() for f in fields(cls)]
    found: dict[str, dict[StateName, str]] = {name: {} for name in names}
    for state, cls in classes.items():
        held = {f.name.replace("_", " "): f for f in fields(cls)}
        for name, kinds in found.items():
            field = held.get(name)
            if field is None:
                kinds[state] = ABSENT
            elif field.default is MISSING and field.default_factory is MISSING:
                kinds[state] = REQUIRED
            else:
                kinds[state] = OPTIONAL
    return found


def tried[S](
    states: Mapping[StateName, S],
    moves: Mapping[Move, Callable[[S], S]],
    name_of: Callable[[S], StateName],
    named: str,
) -> list[Tried]:
    """Every move called on a value of every state; a refusal keeps its words, the id as `ID`."""
    found: list[Tried] = []
    for source, value in states.items():
        for move, call in moves.items():
            try:
                found.append(Tried(source, move, name_of(call(value)), ""))
            except ValueError as refusal:
                found.append(Tried(source, move, None, str(refusal).replace(named, ID)))
    return found


def legal(attempts: list[Tried]) -> frozenset[tuple[StateName, StateName, Move]]:
    """The moves that were taken, each as the state it left, the state it reached and its word."""
    return frozenset((t.source, t.result, t.move) for t in attempts if t.result is not None)


def refused_in(attempts: list[Tried]) -> dict[Move, frozenset[StateName]]:
    """For each move the states that refuse it."""
    return {
        move: frozenset(t.source for t in attempts if t.move is move and t.result is None)
        for move in Move
    }


def refusal_words(attempts: list[Tried]) -> frozenset[str]:
    """The words of every refusal the states give, the id of the item read as `ID`."""
    return frozenset(t.refusal for t in attempts if t.result is None)


def feature_attempts() -> list[Tried]:
    """Each move of a Feature tried on a Feature in each of its five states."""
    backlog = make_feature(make_feature_id(1), "title", ("criterion",), "description", NOW)
    started = started_feature(backlog, NOW)
    states: dict[StateName, FeatureState] = {
        StateName.BACKLOG: backlog,
        StateName.STARTED: started,
        StateName.BLOCKED: blocked_feature(started, "reason", "owner", NOW),
        StateName.COMPLETED: completed_feature(started, NOW, NO_COMMIT),
        StateName.REMOVED: removed_feature(backlog, "reason", NOW),
    }
    calls: dict[Move, Callable[[FeatureState], FeatureState]] = {
        Move.START: lambda f: started_feature(f, NOW),
        Move.BLOCK: lambda f: blocked_feature(f, "reason", "owner", NOW),
        Move.UNBLOCK: unblocked_feature,
        Move.COMPLETE: lambda f: completed_feature(f, NOW, NO_COMMIT),
        Move.REMOVE: lambda f: removed_feature(f, "reason", NOW),
    }
    return tried(states, calls, state_name, "F-0001")


def code_forms() -> frozenset[tuple[str, str]]:
    """Each form a kind of work item takes, as the kind in lower case and the key of its form.

    The form of a Bug that no `fgraph add` writes, the defect it was read as, is left out.
    """
    return frozenset(
        (kind.noun.lower(), FORM_KEYS[form.__name__])
        for kind in (STORY, UPKEEP, BUG, SPIKE, RISK)
        for form in kind.takes
        if form.__name__ in FORM_KEYS
    )


def filed_form(criterion: Mapping[str, object]) -> str:
    """The key of the form a filed criterion has: the one key of FORM_KEYS that holds a value."""
    return next(key for key in FORM_KEYS.values() if criterion.get(key) is not None)


def kinds_ending() -> list[tuple[str, bool]]:
    """Each kind of work item in order, with whether its work ends in a decision with an answer."""
    answered = {"Hypothesis", "Comparison", "Hazard"}
    return [
        (kind.noun, all(form.__name__ in answered for form in kind.takes))
        for kind in (STORY, UPKEEP, BUG, SPIKE, RISK)
    ]


def risk_answers() -> frozenset[str]:
    """The four answers a Risk ends in."""
    return frozenset(answer.value for answer in RiskAnswer)


def spike_answers() -> tuple[str, ...]:
    """The answers of the hypothesis of a Spike, in the order the code lists them."""
    return get_args(Reply)


def verify_answers() -> tuple[str, ...]:
    """The answers `fgraph verify` is given, in the order the code lists them."""
    return get_args(Verdict)


def task_attempts() -> list[Tried]:
    """Each move of a Task tried on a Task in each of its five states."""
    backlog = make_task(make_task_id(1), "title", "output", "description", NOW)
    started = task_started(backlog, NOW)
    states: dict[StateName, TaskState] = {
        StateName.BACKLOG: backlog,
        StateName.STARTED: started,
        StateName.BLOCKED: task_blocked(started, "reason", "owner", NOW),
        StateName.COMPLETED: task_completed(started, NOW, NO_COMMIT),
        StateName.REMOVED: task_removed(backlog, "reason", NOW),
    }
    calls: dict[Move, Callable[[TaskState], TaskState]] = {
        Move.START: lambda t: task_started(t, NOW),
        Move.BLOCK: lambda t: task_blocked(t, "reason", "owner", NOW),
        Move.UNBLOCK: task_unblocked,
        Move.COMPLETE: lambda t: task_completed(t, NOW, NO_COMMIT),
        Move.REMOVE: lambda t: task_removed(t, "reason", NOW),
    }
    return tried(states, calls, task_state_name, "T-0001")


def work_item_attempts(risk: bool = False) -> list[Tried]:
    """Each move of a work item tried on a Story in each of its five states; a Risk when asked.

    A started value holds its one Task completed, so that its completion is the move the state
    takes; a Risk is completed with its decision, and its Backlog value holds no Task, the one a
    Risk is completed from.
    """
    task = make_task(make_task_id(1), "title", "output", "description", NOW)
    if risk:
        bare = make_work_item(make_risk_id(1), "title", make_hazard("trigger", "impact"), "", NOW)
    else:
        bare = make_work_item(
            make_story_id(1), "title", make_scenario("given", "when", "then"), "", NOW
        )
    backlog = bare if risk else append_task(bare, task)
    held = append_task(bare, task)
    started = completed_task(
        started_task(started_work_item(held, NOW), task.id, NOW), task.id, NOW, NO_COMMIT
    )
    decision = make_decision("reason", "accepted") if risk else None
    states: dict[StateName, WorkItemState] = {
        StateName.BACKLOG: backlog,
        StateName.STARTED: started,
        StateName.BLOCKED: blocked_work_item(started, "reason", "owner", NOW),
        StateName.COMPLETED: completed_work_item(started, NOW, NO_COMMIT, decision),
        StateName.REMOVED: removed_work_item(held, "reason", NOW),
    }
    calls: dict[Move, Callable[[WorkItemState], WorkItemState]] = {
        Move.START: lambda i: started_work_item(i, NOW),
        Move.BLOCK: lambda i: blocked_work_item(i, "reason", "owner", NOW),
        Move.UNBLOCK: unblocked_work_item,
        Move.COMPLETE: lambda i: completed_work_item(i, NOW, NO_COMMIT, decision),
        Move.REMOVE: lambda i: removed_work_item(i, "reason", NOW),
    }
    return tried(states, calls, work_item_state_name, "S-0001" if not risk else "R-0001")
