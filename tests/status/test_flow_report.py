"""The flow of the record: the work items completed per week and the cycle of the last ones."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Never

import pytest

from flowgraph.criterion import make_scenario
from flowgraph.knowledge import DECISION, make_knowledge_line
from flowgraph.status.flow_report import (
    FlowAskedError,
    flow_output,
    flow_report,
    report_json,
    report_text,
    superseded_times,
)
from flowgraph.store.store import Store
from flowgraph.story import STORY
from flowgraph.work_item import WorkItemRow, flow_times, make_work_item

pytestmark = pytest.mark.view

NOW = datetime(2026, 3, 1, tzinfo=UTC)
DAY = timedelta(days=1)
WEEK = 7 * DAY
CREATED = NOW - 100 * DAY


def done(
    number: int, took: timedelta, ago: timedelta, started: bool = True, state: str = "completed"
) -> WorkItemRow:
    """A work item completed that long before NOW, after that cycle, in the state given."""
    end = NOW - ago
    return WorkItemRow(
        f"S-{number:04}",
        "a title",
        state,
        created=CREATED,
        started=end - took if started else None,
        completed=end,
    )


def timed_rows(*rows: WorkItemRow) -> list[WorkItemRow]:
    """The rows with the times of their flow, as the timed store sets them."""
    return [
        replace(row, flow=flow_times(row.created, row.started, row.completed, NOW)) for row in rows
    ]


def weeks_of(*rows: WorkItemRow, weeks: int = 4) -> tuple[int, ...]:
    """The counts of the windows of the rows."""
    return flow_report(timed_rows(*rows), NOW, weeks, 10).weeks


def test_an_item_completed_at_the_clock_is_this_week() -> None:
    assert weeks_of(done(1, DAY, timedelta(0))) == (1, 0, 0, 0)


def test_an_item_completed_just_after_seven_days_ago_is_this_week() -> None:
    assert weeks_of(done(1, DAY, WEEK - timedelta(seconds=1))) == (1, 0, 0, 0)


def test_an_item_completed_at_seven_days_ago_is_one_week_ago() -> None:
    assert weeks_of(done(1, DAY, WEEK)) == (0, 1, 0, 0)


def test_an_item_completed_before_the_last_window_is_counted_in_none() -> None:
    assert weeks_of(done(1, DAY, 4 * WEEK)) == (0, 0, 0, 0)


def test_an_item_completed_after_the_clock_is_counted_in_none() -> None:
    assert weeks_of(done(1, DAY, -DAY)) == (0, 0, 0, 0)


def test_a_removed_item_is_not_counted() -> None:
    assert weeks_of(done(1, DAY, DAY, state="removed")) == (0, 0, 0, 0)


def test_an_item_in_progress_is_not_counted() -> None:
    assert weeks_of(done(1, DAY, DAY, state="started")) == (0, 0, 0, 0)


def test_the_windows_are_as_many_as_the_weeks_asked() -> None:
    assert weeks_of(done(1, DAY, DAY), weeks=2) == (1, 0)


def test_the_median_of_an_odd_count_is_the_middle() -> None:
    rows = [done(1, DAY, DAY), done(2, timedelta(hours=2), 2 * DAY), done(3, 5 * DAY, 3 * DAY)]
    assert flow_report(timed_rows(*rows), NOW, 4, 10).median == 86400


def test_the_median_of_an_even_count_is_the_mean_of_the_two_middle() -> None:
    rows = [done(1, DAY, DAY), done(2, 3 * DAY, 2 * DAY)]
    assert flow_report(timed_rows(*rows), NOW, 4, 10).median == 172800


def test_the_longest_holds_its_id_and_its_seconds() -> None:
    rows = [done(1, DAY, DAY), done(2, 3 * DAY, 2 * DAY), done(3, timedelta(hours=1), 3 * DAY)]
    assert flow_report(timed_rows(*rows), NOW, 4, 10).longest == ("S-0002", 259200)


def test_last_cuts_the_cycle_to_the_newest_completed() -> None:
    rows = [done(1, 5 * DAY, 3 * DAY), done(2, DAY, 2 * DAY), done(3, 2 * DAY, DAY)]
    assert flow_report(timed_rows(*rows), NOW, 4, 2).longest == ("S-0003", 172800)


def test_the_count_is_of_the_items_the_cycle_holds() -> None:
    rows = [done(1, DAY, 3 * DAY), done(2, DAY, 2 * DAY), done(3, DAY, DAY)]
    assert flow_report(timed_rows(*rows), NOW, 4, 2).count == 2


def test_no_completed_item_gives_no_median_and_no_longest() -> None:
    report = flow_report([], NOW, 4, 10)
    assert (report.median, report.longest) == (None, None)


def test_an_item_completed_without_a_start_is_counted_in_the_windows() -> None:
    assert weeks_of(done(1, DAY, DAY, started=False)) == (1, 0, 0, 0)


def test_an_item_completed_without_a_start_is_out_of_the_cycle() -> None:
    assert flow_report(timed_rows(done(1, DAY, DAY, started=False)), NOW, 4, 10).count == 0


def test_the_text_lists_the_windows_and_the_cycle() -> None:
    rows = [done(1, DAY, DAY), done(2, timedelta(hours=2), 2 * DAY), done(3, 5 * DAY, 9 * DAY)]
    report = flow_report(timed_rows(*rows), NOW, 4, 10, added=[NOW], noted=[NOW - WEEK])
    assert report_text(report).splitlines() == [
        "throughput, completed per week, last 4 weeks",
        "  this week  2  terms 1  noted 0  superseded 0",
        "  1 week ago  1  terms 0  noted 1  superseded 0",
        "  2 weeks ago  0  terms 0  noted 0  superseded 0",
        "  3 weeks ago  0  terms 0  noted 0  superseded 0",
        "cycle time, last 10 completed work items",
        "  median 1d, longest 5d (S-0003)",
    ]


def test_the_text_of_no_completed_item_says_none() -> None:
    assert report_text(flow_report([], NOW, 1, 10)).splitlines()[-1] == (
        "  median none, longest none"
    )


def test_the_document_holds_sorted_keys_and_the_same_numbers() -> None:
    rows = [done(1, DAY, DAY), done(2, timedelta(hours=2), 2 * DAY)]
    text = report_json(flow_report(timed_rows(*rows), NOW, 2, 10))
    assert (list(json.loads(text)), json.loads(text)["throughput"], json.loads(text)["cycle"]) == (
        ["cycle", "knowledge", "terms", "throughput"],
        {"weeks": [2, 0]},
        {
            "count": 2,
            "longest": {"id": "S-0001", "seconds": 86400},
            "median_seconds": 46800,
        },
    )


def test_the_document_counts_the_terms_per_week() -> None:
    document = json.loads(report_json(flow_report([], NOW, 2, 10, added=[NOW, NOW - WEEK])))
    assert document["terms"] == {"weeks": [1, 1]}


def test_the_document_counts_the_lines_noted_and_superseded_per_week() -> None:
    superseded = [NOW - WEEK - DAY]
    document = json.loads(
        report_json(flow_report([], NOW, 2, 10, noted=[NOW], superseded=superseded))
    )
    assert document["knowledge"] == {"noted": {"weeks": [1, 0]}, "superseded": {"weeks": [0, 1]}}


def test_a_line_superseded_twice_is_counted_once_at_the_first_superseding() -> None:
    second = make_knowledge_line(DECISION, "a decision", NOW, supersedes=("S-0001#1",))
    first = make_knowledge_line(DECISION, "a decision", NOW - DAY, supersedes=("S-0001#1",))
    assert superseded_times([second, first]) == [NOW - DAY]


def test_the_document_of_no_completed_item_holds_null() -> None:
    assert json.loads(report_json(flow_report([], NOW, 1, 10)))["cycle"] == {
        "count": 0,
        "longest": None,
        "median_seconds": None,
    }


def never(*_: object) -> Never:
    """A read of the record that the check never asks for."""
    raise AssertionError("the store is asked for what the check never asks")


def listing(rows: list[WorkItemRow]) -> Store:
    """A store whose Stories are the rows given and which holds no other work item."""
    return Store(
        find_work_item_rows=lambda kind: list(rows) if kind == STORY else [],
        load_work_item=lambda item_id: make_work_item(
            item_id, "a title", make_scenario("a", "b", "c"), "", CREATED
        ),
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def test_the_output_reads_the_rows_of_the_store_up_to_the_clock() -> None:
    out = flow_output(listing([done(1, DAY, DAY)]), NOW, 1, 10, "text")
    assert out.splitlines()[-1] == "  median 1d, longest 1d (S-0001)"


def test_the_output_in_json_ends_with_a_newline() -> None:
    assert flow_output(listing([]), NOW, 1, 10, "json").endswith("}\n")


@pytest.mark.parametrize(("weeks", "last", "format_"), [(0, 10, "text"), (4, 0, "text")])
def test_a_count_below_one_is_refused_naming_it(weeks: int, last: int, format_: str) -> None:
    with pytest.raises(FlowAskedError, match="0"):
        flow_output(listing([]), NOW, weeks, last, format_)


def test_another_format_is_refused_naming_the_word_and_the_two_formats() -> None:
    with pytest.raises(FlowAskedError, match=r"'xml'.*text.*json"):
        flow_output(listing([]), NOW, 4, 10, "xml")
