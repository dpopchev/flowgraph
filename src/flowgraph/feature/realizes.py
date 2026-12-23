"""The criterion of a Feature a work item realizes: the text at its place, read from the Feature."""

from collections.abc import Iterable, Sequence
from typing import assert_never

from flowgraph.feature.model import FeatureNotFoundError, LoadFeature
from flowgraph.parent import (
    CriterionPlace,
    FeatureId,
    NoCriterion,
    Parent,
    Realizes,
    RealizesError,
    Standalone,
    feature_id_text,
    parse_feature_id,
)
from flowgraph.task import StateName
from flowgraph.work_item import WorkItemId, WorkItemRow, work_item_id_text


def criterion_at(criteria: Sequence[str], number: int) -> str:
    """The criterion at that place counted from 1; empty when the list has none there."""
    return criteria[number - 1] if 1 <= number <= len(criteria) else ""


def realized_text(load_feature: LoadFeature, parent: str, realizes: int | None) -> str:
    """The text of the criterion a work item under that parent realizes.

    Empty when it names none or has no parent, and then no Feature is loaded, and empty when the
    Feature has no criterion there. Raises FeatureNotFoundError when the record holds no
    Feature of that id.
    """
    if realizes is None or not parent:
        return ""
    return criterion_at(load_feature(parse_feature_id(parent)).criteria, realizes)


def check_realized(load_feature: LoadFeature, parent: Parent, realizes: Realizes) -> None:
    """Check that the Feature the work item is under has the criterion it names.

    No criterion, or standing alone, asks nothing and loads no Feature. Raises
    FeatureNotFoundError when the record holds no such Feature and RealizesError naming the
    Feature and the count of its criteria when it has none at that place.
    """
    match realizes:
        case NoCriterion():
            return
        case CriterionPlace(number=number):
            match parent:
                case Standalone():
                    return
                case FeatureId():
                    criteria = load_feature(parent).criteria
                    if not criterion_at(criteria, number):
                        raise RealizesError(
                            f"{feature_id_text(parent)} has no criterion {number}: "
                            f"its criteria count from 1 to {len(criteria)}"
                        )
                case _ as unreachable:
                    assert_never(unreachable)
        case _ as unreachable:
            assert_never(unreachable)


def check_synced(
    load_here: LoadFeature,
    load_main: LoadFeature | None,
    item: WorkItemId,
    state: StateName,
    parent: Parent,
) -> None:
    """Check that the criteria of the Feature a work item is under are those main holds.

    The work item is named by its id and its state. The one under no Feature asks nothing, and
    neither does a store that cannot read main or a main that holds no such Feature: the check
    of the place against the criteria here stands alone. Raises RealizesError naming the work
    item, its state and the Feature, and fgraph sync, when the criteria of the copy here differ
    from those of main.
    """
    if load_main is None or not isinstance(parent, FeatureId):
        return
    try:
        main = load_main(parent).criteria
    except FeatureNotFoundError:
        return
    if tuple(load_here(parent).criteria) != tuple(main):
        raise RealizesError(
            f"{work_item_id_text(item)} is {state}: the criteria of {feature_id_text(parent)} "
            "in its worktree are behind main -- run fgraph sync in its worktree first"
        )


def check_realized_kept(
    feature: FeatureId, was: Sequence[str], now: Sequence[str], rows: Iterable[WorkItemRow]
) -> None:
    """Check that an amend of the criteria leaves each criterion a work item realizes in place.

    A completed work item keeps the text at its place; a work item in Backlog, started or blocked
    may have that text rewritten at its place, but no other place for a text still in the list,
    asked before a place past the criteria left, and no place past them for a text gone, nor the
    text of another place of the old list put at its place with its own taken away. A removed work
    item and one realizing none are no concern of it. Raises RealizesError, naming the first
    work item by its id, its state, the Feature and the place and text it realizes, when the
    check fails.
    """
    named = feature_id_text(feature)
    for row in sorted(rows, key=lambda held: held.id):
        if row.realizes is None or row.state == StateName.REMOVED:
            continue
        text = criterion_at(was, row.realizes)
        if row.state == StateName.COMPLETED:
            if text != criterion_at(now, row.realizes):
                raise RealizesError(
                    f"{named} cannot change its criteria: {row.id} is completed for criterion "
                    f"{row.realizes}, {text} -- keep that text at place {row.realizes}"
                )
            continue
        here = criterion_at(now, row.realizes)
        if here != text and text in now:
            raise RealizesError(_moved_line(named, row, text, list(now).index(text) + 1))
        if not here:
            state = "in backlog" if row.state == StateName.BACKLOG else StateName.STARTED
            raise RealizesError(
                f"{named} cannot change its criteria: {row.id} is {state} for criterion "
                f"{row.realizes}, {text} -- point it at another criterion first"
            )
        if here != text and here in was:
            raise RealizesError(_replaced_line(named, row, text))


def _moved_line(named: str, row: WorkItemRow, text: str, place: int) -> str:
    """The refusal for a work item whose text moves to that place, with the way out of its state."""
    state = "in backlog" if row.state == StateName.BACKLOG else row.state
    way, then = "point it at none first", "then at that place"
    if row.state != StateName.BACKLOG:
        way += " with its deviation"
        then = "then, after fgraph sync in its worktree, at that place"
    return (
        f"{named} cannot change its criteria: {row.id} is {state} for criterion "
        f"{row.realizes}, {text} -- that text moves to place {place}; {way}, {then}"
    )


def _replaced_line(named: str, row: WorkItemRow, text: str) -> str:
    """The refusal for a work item whose text is gone and whose place holds another old text."""
    state = "in backlog" if row.state == StateName.BACKLOG else row.state
    way, then = "point it at none first", "then at another criterion"
    if row.state != StateName.BACKLOG:
        way += " with its deviation"
        then = "then, after fgraph sync in its worktree, at another criterion"
    return (
        f"{named} cannot change its criteria: {row.id} is {state} for criterion "
        f"{row.realizes}, {text} -- that text is taken away and another takes its place; "
        f"{way}, {then}"
    )
