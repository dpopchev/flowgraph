"""The movement of one term: what was completed about it, what changed its files, what is open.

Pure but for the shell, flow_term_output, which reads the store and is handed the files of the
term and the commits since a time by its caller, since the git of the files lives above this
package. A term is its own name alone, never the terms below it; the clock is a parameter and a
week is a window of 7 x 24 hours ending there, as in flowgraph.status.flow_report.
"""

import json
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from flowgraph.output_format import OutputFormat
from flowgraph.status.flow_report import (
    WEEK,
    FlowAskedError,
    check_asked,
    week_label,
    window_counts,
)
from flowgraph.status.next import StartLimit, start_now_ids
from flowgraph.status.rows import BACKLOG, COMPLETED, rows_by_id
from flowgraph.status.view import status_rows
from flowgraph.store.store import Store
from flowgraph.work_item import BLOCKED, STARTED, WorkItemRow

# The prefix of the id of a Bug, and the states in which one is open.
_BUG = "B-"
_OPEN = (BACKLOG, STARTED, BLOCKED)

# The files of a term, as fgraph about lists them; and the commits since a time, newest first.
type FilesOf = Callable[[str], Collection[str]]
type Changes = Callable[[datetime], list[tuple[datetime, list[str]]]]


@dataclass(frozen=True)
class TermFlow:
    """The movement of a term: its counts per window, this week first, and its open work.

    `completed` counts the work items completed about the term, `commits` the commits that
    changed a file of the term, each once; `open_bugs` and `can_start` are ids in order.
    """

    term: str
    completed: tuple[int, ...]
    commits: tuple[int, ...]
    open_bugs: tuple[str, ...]
    can_start: tuple[str, ...]


def term_flow(
    term: str,
    rows: Iterable[WorkItemRow],
    start_now: Iterable[str],
    files: Collection[str],
    changes: Iterable[tuple[datetime, Sequence[str]]],
    now: datetime,
    weeks: int,
) -> TermFlow:
    """The movement of the term over the rows, the ids that can start now, its files and commits.

    A commit counts once, in the window of its time, when it changed at least one of the files; a
    Feature, which is no row, is never listed as work that can start.
    """
    about = [row for row in rows if term in row.about]
    done = [row.completed for row in about if row.state == COMPLETED and row.completed]
    touched = [at for at, paths in changes if any(path in files for path in paths)]
    bugs = [row.id for row in about if row.id.startswith(_BUG) and row.state in _OPEN]
    named = {row.id for row in about}
    return TermFlow(
        term,
        window_counts(done, now, weeks),
        window_counts(touched, now, weeks),
        tuple(bugs),
        tuple(id_ for id_ in start_now if id_ in named),
    )


def _listed(label: str, ids: Sequence[str]) -> list[str]:
    """The line `label (N)` and one indented line for each id."""
    return [f"{label} ({len(ids)})", *(f"  {id_}" for id_ in ids)]


def term_text(flow: TermFlow) -> str:
    """The flow as lines: the term, one per window, then the open Bugs and the work to start."""
    lines = [f"term {flow.term}, last {len(flow.completed)} weeks"]
    for week, (done, commits) in enumerate(zip(flow.completed, flow.commits, strict=True)):
        lines.append(f"  {week_label(week)}  completed {done}  commits {commits}")
    lines += _listed("open Bugs", flow.open_bugs) + _listed("can start", flow.can_start)
    return "\n".join(lines) + "\n"


def term_json(flow: TermFlow) -> str:
    """The flow as one document with sorted keys, ending with a newline."""
    document = {
        "about": flow.term,
        "can_start": list(flow.can_start),
        "commits": {"weeks": list(flow.commits)},
        "completed": {"weeks": list(flow.completed)},
        "open_bugs": list(flow.open_bugs),
    }
    return json.dumps(document, sort_keys=True, indent=2) + "\n"


def flow_term_output(
    store: Store,
    now: datetime,
    weeks: int,
    last: int,
    format_: str,
    term: str,
    limit: StartLimit,
    files_of: FilesOf,
    changes_since: Changes,
) -> str:
    """The text or the JSON of the movement of the term, read at that clock.

    Raises FlowAskedError as check_asked does, and naming the word when it is no term of the
    record; `last` is checked and not used. Git is read once, for the commits since the start of
    the oldest window, and not at all when the term has no file.
    """
    check_asked(weeks, last, format_)
    if term not in store.terms.find_term_names():
        raise FlowAskedError(f"--about {term!r} is no term of the record")
    files = files_of(term)
    changes = changes_since(now - weeks * WEEK) if files else []
    rows = rows_by_id(store).values()
    start_now = start_now_ids(status_rows(store, limit))
    flow = term_flow(term, rows, start_now, files, changes, now, weeks)
    return term_json(flow) if format_ == OutputFormat.JSON else term_text(flow)
