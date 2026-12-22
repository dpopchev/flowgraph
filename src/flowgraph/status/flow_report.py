"""The flow of the whole record: the work items completed per week and the cycle of the last ones.

Pure but for the store that flow_output reads: the clock is a parameter, never read here. A week is
a window of 7 x 24 hours ending at the clock, the first of them `this week`; a work item counts in
the window its completed time falls in, (start, end], and one completed after the clock in none.
The terms added and the knowledge lines noted or superseded count in the window of their own time.
"""

import json
import statistics
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from flowgraph.knowledge import KnowledgeLine
from flowgraph.output_format import OutputFormat
from flowgraph.parent import parse_feature_id
from flowgraph.status.rows import COMPLETED
from flowgraph.status.timed import timed
from flowgraph.store.store import KINDS, Store
from flowgraph.work_item import Kind, WorkItemRow, parse_work_item_id, span_text

WEEK = timedelta(days=7)


class FlowAskedError(ValueError):
    """A count of the flow below 1, or a format of it that is none there is."""


@dataclass(frozen=True)
class FlowReport:
    """The work items completed in each window, the newest first, and the cycle of the last ones.

    `last` is the count asked; `count` is how many completed work items held a cycle. The median
    is of whole seconds, the longest holds its id and its seconds; both are none for no cycle.
    `terms`, `noted` and `superseded` count the terms added, the knowledge lines noted and the
    knowledge lines superseded in each window, the same windows as the work items completed.
    """

    weeks: tuple[int, ...]
    last: int
    count: int
    median: int | None
    longest: tuple[str, int] | None
    terms: tuple[int, ...]
    noted: tuple[int, ...]
    superseded: tuple[int, ...]


def window_counts(times: Iterable[datetime], now: datetime, weeks: int) -> tuple[int, ...]:
    """The count of the times in each window of a week, this week first; after now, in none."""
    counts = [0] * weeks
    for at in times:
        week = (now - at) // WEEK if at <= now else weeks
        if week < weeks:
            counts[week] += 1
    return tuple(counts)


def superseded_times(lines: Iterable[KnowledgeLine]) -> list[datetime]:
    """The time each superseded line is superseded: the earliest noted line that names its ref.

    A line superseded by several lines is counted once, at the first of them.
    """
    first: dict[str, datetime] = {}
    for line in lines:
        for ref in line.supersedes:
            first[ref] = min(first.get(ref, line.noted), line.noted)
    return list(first.values())


def flow_report(
    rows: Iterable[WorkItemRow],
    now: datetime,
    weeks: int,
    last: int,
    added: Iterable[datetime] = (),
    noted: Iterable[datetime] = (),
    superseded: Iterable[datetime] = (),
) -> FlowReport:
    """The report of the completed rows: their count per window of a week and their last cycles.

    A completed row with no start counts in its window and holds no cycle. The times given count
    the terms added and the knowledge lines noted and superseded, each in its window.
    """
    done = [(row.completed, row) for row in rows if row.state == COMPLETED and row.completed]
    newest = sorted(((c, row) for c, row in done if row.flow), key=lambda each: each[0])
    cycles = [
        (row.id, int(row.flow.cycle.total_seconds())) for _, row in newest[::-1][:last] if row.flow
    ]
    longest = max(cycles, key=lambda cycle: cycle[1]) if cycles else None
    median = int(statistics.median(seconds for _, seconds in cycles)) if cycles else None
    return FlowReport(
        window_counts((completed for completed, _ in done), now, weeks),
        last,
        len(cycles),
        median,
        longest,
        window_counts(added, now, weeks),
        window_counts(noted, now, weeks),
        window_counts(superseded, now, weeks),
    )


def week_label(week: int) -> str:
    """The words of a window: `this week` for the first, then `1 week ago`, `2 weeks ago`."""
    return "this week" if week == 0 else f"{week} week{'s' if week > 1 else ''} ago"


def report_text(report: FlowReport) -> str:
    """The report as lines: one per window, this week first, then the median and the longest."""
    lines = [f"throughput, completed per week, last {len(report.weeks)} weeks"]
    for week, count in enumerate(report.weeks):
        lines.append(
            f"  {week_label(week)}  {count}  terms {report.terms[week]}  noted {report.noted[week]}"
            f"  superseded {report.superseded[week]}"
        )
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
        "cycle": {"count": report.count, "longest": longest, "median_seconds": report.median},
        "knowledge": {
            "noted": {"weeks": list(report.noted)},
            "superseded": {"weeks": list(report.superseded)},
        },
        "terms": {"weeks": list(report.terms)},
        "throughput": {"weeks": list(report.weeks)},
    }
    return json.dumps(document, sort_keys=True, indent=2) + "\n"


def knowledge_lines(store: Store, items: Iterable[tuple[Kind, WorkItemRow]]) -> list[KnowledgeLine]:
    """The knowledge lines of every work item given and of every Feature of the record, as read."""
    held = [store.load_work_item(parse_work_item_id(kind, row.id)) for kind, row in items]
    features = [
        store.features.load_feature(parse_feature_id(text))
        for text in store.features.find_feature_ids()
    ]
    return [line for each in (*held, *features) for line in each.knowledge]


def check_asked(weeks: int, last: int, format_: str) -> None:
    """Raise FlowAskedError naming the count when weeks or last is below 1, and the word and the
    two formats when the format is neither; the flow of the whole record and that of a term ask."""
    for name, count in (("--weeks", weeks), ("--last", last)):
        if count < 1:
            raise FlowAskedError(f"{name} {count} is below 1, the least it counts")
    if format_ not in (OutputFormat.TEXT, OutputFormat.JSON):
        raise FlowAskedError(
            f"--format {format_!r} is not {OutputFormat.TEXT} or {OutputFormat.JSON}, "
            "the two formats of flow"
        )


def flow_output(store: Store, now: datetime, weeks: int, last: int, format_: str) -> str:
    """The text or the JSON of the flow of the whole record, read at that clock.

    Raises FlowAskedError as check_asked does; the record is not read then.
    """
    check_asked(weeks, last, format_)
    reader = timed(store, lambda: now)
    items = [(kind, row) for kind in KINDS for row in reader.find_work_item_rows(kind)]
    lines = knowledge_lines(store, items)
    added = [store.terms.load_term(name).added for name in store.terms.find_term_names()]
    report = flow_report(
        [row for _, row in items],
        now,
        weeks,
        last,
        added=added,
        noted=[line.noted for line in lines],
        superseded=superseded_times(lines),
    )
    return report_text(report) if format_ == OutputFormat.TEXT else report_json(report)
