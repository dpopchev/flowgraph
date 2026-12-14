"""The movement of one term: the work items completed about it, the commits that changed its
files, its open Bugs and the work about it that can start, in text and in JSON (S-0295)."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from flowgraph.status.flow_report import FlowAskedError
from flowgraph.status.flow_term import TermFlow, flow_term_output, term_flow, term_json, term_text
from flowgraph.status.next import NEXT_ONLY
from flowgraph.store.term_store import TermStore
from flowgraph.work_item import WorkItemRow
from tests.status.test_flow_report import listing

pytestmark = pytest.mark.view

NOW = datetime(2026, 3, 1, tzinfo=UTC)
DAY = timedelta(days=1)
WEEK = 7 * DAY
CREATED = NOW - 100 * DAY
TERM = "shipment"


def row(
    id_: str, state: str = "backlog", ago: timedelta | None = None, about: tuple[str, ...] = (TERM,)
) -> WorkItemRow:
    """A work item in the state given, about the terms, completed that long before NOW if asked."""
    done = None if ago is None else NOW - ago
    return WorkItemRow(id_, "a title", state, created=CREATED, completed=done, about=list(about))


def flow(
    rows: list[WorkItemRow] | None = None,
    start_now: list[str] | None = None,
    files: set[str] | None = None,
    changes: list[tuple[datetime, list[str]]] | None = None,
    weeks: int = 3,
) -> TermFlow:
    """The flow of the term over the rows, the ids that can start, its files and the commits."""
    return term_flow(TERM, rows or [], start_now or [], files or set(), changes or [], NOW, weeks)


def test_the_work_items_completed_about_the_term_count_in_their_week() -> None:
    rows = [row("S-0001", "completed", DAY), row("S-0002", "completed", WEEK + DAY)]
    assert flow(rows).completed == (1, 1, 0)


def test_a_work_item_completed_about_another_term_or_about_none_is_not_counted() -> None:
    rows = [row("S-0001", "completed", DAY, ("other",)), row("S-0002", "completed", DAY, ())]
    assert flow(rows).completed == (0, 0, 0)


def test_a_work_item_not_completed_or_completed_before_the_weeks_is_not_counted() -> None:
    rows = [row("S-0001", "started"), row("S-0002", "completed", 3 * WEEK)]
    assert flow(rows).completed == (0, 0, 0)


def test_a_commit_that_changed_a_file_of_the_term_counts_in_its_week() -> None:
    changes = [
        (NOW - DAY, ["a.py"]),
        (NOW - WEEK - DAY, ["b.py"]),
        (NOW - 2 * WEEK - DAY, ["a.py"]),
    ]
    assert flow(files={"a.py"}, changes=changes).commits == (1, 0, 1)


def test_a_commit_that_changed_two_files_of_the_term_counts_once() -> None:
    assert flow(files={"a.py", "b.py"}, changes=[(NOW - DAY, ["a.py", "b.py"])]).commits == (
        1,
        0,
        0,
    )


def test_a_commit_that_changed_no_file_of_the_term_is_not_counted() -> None:
    assert flow(files={"a.py"}, changes=[(NOW - DAY, ["other.py"])]).commits == (0, 0, 0)


def test_a_term_with_no_file_counts_no_commit() -> None:
    assert flow(files=set(), changes=[(NOW - DAY, ["a.py"])]).commits == (0, 0, 0)


def test_a_commit_after_the_clock_or_before_the_weeks_is_not_counted() -> None:
    changes = [(NOW + DAY, ["a.py"]), (NOW - 3 * WEEK, ["a.py"])]
    assert flow(files={"a.py"}, changes=changes).commits == (0, 0, 0)


def test_the_open_bugs_are_those_of_the_term_in_the_backlog_or_in_progress_in_order() -> None:
    rows = [
        row("B-0001", "started"),
        row("B-0002", "completed", DAY),
        row("B-0003", "backlog", about=("other",)),
        row("B-0004", "blocked"),
        row("S-0005", "backlog"),
        row("B-0006", "removed"),
        row("B-0007", "backlog"),
    ]
    assert flow(rows).open_bugs == ("B-0001", "B-0004", "B-0007")


def test_the_work_that_can_start_is_that_about_the_term_and_no_feature() -> None:
    rows = [row("S-0001"), row("S-0002", about=("other",)), row("B-0003")]
    assert flow(rows, ["S-0002", "F-0001", "B-0003", "S-0001"]).can_start == ("B-0003", "S-0001")


def counted() -> TermFlow:
    """A flow of two weeks: 2 and 0 completed, 5 and 1 commits, two Bugs, one Story to start."""
    return TermFlow(TERM, (2, 0), (5, 1), ("B-0001", "B-0002"), ("S-0004",))


def test_the_text_lists_the_weeks_the_bugs_and_the_work_that_can_start() -> None:
    assert term_text(counted()) == (
        "term shipment, last 2 weeks\n"
        "  this week  completed 2  commits 5\n"
        "  1 week ago  completed 0  commits 1\n"
        "open Bugs (2)\n"
        "  B-0001\n"
        "  B-0002\n"
        "can start (1)\n"
        "  S-0004\n"
    )


def test_the_text_of_a_term_with_no_bug_and_nothing_to_start_lists_no_id() -> None:
    quiet = replace(counted(), open_bugs=(), can_start=())
    assert term_text(quiet).endswith("open Bugs (0)\ncan start (0)\n")


def test_the_document_holds_the_same_counts_and_ids_with_sorted_keys() -> None:
    out = term_json(counted())
    assert (json.loads(out), out.index('"about"') < out.index('"open_bugs"')) == (
        {
            "about": TERM,
            "can_start": ["S-0004"],
            "commits": {"weeks": [5, 1]},
            "completed": {"weeks": [2, 0]},
            "open_bugs": ["B-0001", "B-0002"],
        },
        True,
    )


def test_a_name_that_is_no_term_is_refused_naming_it() -> None:
    held = TermStore(lambda name: pytest.fail(name), lambda term: None, lambda: [TERM])
    store = replace(listing([]), terms=held)
    with pytest.raises(FlowAskedError, match="nope"):
        flow_term_output(store, NOW, 3, 10, "text", "nope", NEXT_ONLY, lambda _: [], lambda s: [])
