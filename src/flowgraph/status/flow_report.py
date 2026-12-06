"""The flow of the whole record: the work items completed per week and the cycle of the last ones.

Pure but for the store that flow_output reads: the clock is a parameter, never read here. A week is
a window of 7 x 24 hours ending at the clock, the first of them `this week`; a work item counts in
the window its completed time falls in, (start, end], and one completed after the clock in none.
"""

import json
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from flowgraph.status.document import JSON, TEXT
from flowgraph.status.rows import COMPLETED
from flowgraph.status.timed import timed
from flowgraph.store.store import KINDS, Store
from flowgraph.work_item import WorkItemRow, span_text

WEEK = timedelta(days=7)


class FlowAskedError(ValueError):
    """A count of the flow below 1, or a format of it that is none there is."""


@dataclass(frozen=True)
class FlowReport:
    """The work items completed in each window, the newest first, and the cycle of the last ones.

    `last` is the count asked; `count` is how many completed work items held a cycle. The median
    is of whole seconds, the longest holds its id and its seconds; both are none for no cycle.
    """

    weeks: tuple[int, ...]
    last: int
    count: int
    median: int | None
    longest: tuple[str, int] | None


def flow_report(rows: Iterable[WorkItemRow], now: datetime, weeks: int, last: int) -> FlowReport:
    """The report of the completed rows: their count per window of a week and their last cycles.

    A completed row with no start counts in its window and holds no cycle.
    """
    done = [(row.completed, row) for row in rows if row.state == COMPLETED and row.completed]
    counts = [0] * weeks
    for completed, _ in done:
        week = (now - completed) // WEEK if completed <= now else weeks
        if week < weeks:
            counts[week] += 1
    newest = sorted(((c, row) for c, row in done if row.flow), key=lambda each: each[0])
    cycles = [
        (row.id, int(row.flow.cycle.total_seconds())) for _, row in newest[::-1][:last] if row.flow
    ]
    longest = max(cycles, key=lambda cycle: cycle[1]) if cycles else None
    median = int(statistics.median(seconds for _, seconds in cycles)) if cycles else None
    return FlowReport(tuple(counts), last, len(cycles), median, longest)


def report_text(report: FlowReport) -> str:
    """The report as lines: one per window, this week first, then the median and the longest."""
    lines = [f"throughput, completed per week, last {len(report.weeks)} weeks"]
    for week, count in enumerate(report.weeks):
        label = "this week" if week == 0 else f"{week} week{'s' if week > 1 else ''} ago"
        lines.append(f"  {label}  {count}")
    lines.append(f"cycle time, last {report.last} completed work items")
    if report.median is None or report.longest is None:
        lines.append("  median none, longest none")
    else:
        median = span_text(timedelta(seconds=report.median))
        longest = span_text(timedelta(seconds=report.longest[1]))
        lines.append(f"  median {median}, longest {longest} ({report.longest[0]})")
    return "\n".join(lines) + "\n"


def report_json(report: FlowReport) -> str:
    """The report as one document with sorted keys, ending with a newline."""
    longest = (
        None if report.longest is None else {"id": report.longest[0], "seconds": report.longest[1]}
    )
    document = {
        "throughput": {"weeks": list(report.weeks)},
        "cycle": {"count": report.count, "longest": longest, "median_seconds": report.median},
    }
    return json.dumps(document, sort_keys=True, indent=2) + "\n"


def flow_output(store: Store, now: datetime, weeks: int, last: int, format_: str) -> str:
    """The text or the JSON of the flow of the whole record, read at that clock.

    Raises FlowAskedError naming the count when weeks or last is below 1, and the word and the two
    formats when the format is neither; the record is not read then.
    """
    for name, count in (("--weeks", weeks), ("--last", last)):
        if count < 1:
            raise FlowAskedError(f"{name} {count} is below 1, the least it counts")
    if format_ not in (TEXT, JSON):
        raise FlowAskedError(
            f"--format {format_!r} is not {TEXT} or {JSON}, the two formats of flow"
        )
    reader = timed(store, lambda: now)
    rows = [row for kind in KINDS for row in reader.find_work_item_rows(kind)]
    report = flow_report(rows, now, weeks, last)
    return report_text(report) if format_ == TEXT else report_json(report)
