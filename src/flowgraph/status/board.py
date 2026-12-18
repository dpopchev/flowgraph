"""The board of status: Backlog, In Progress and Completed as columns side by side.

A view: one line an item, `id  title`, cut to its column; Removed and the Inbox are left out.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import zip_longest

from flowgraph.feature import FeatureRow
from flowgraph.status.buckets import (
    BACKLOG_BUCKET,
    BUCKETS,
    COMPLETED_BUCKET,
    IN_PROGRESS_BUCKET,
    is_listed_in,
)
from flowgraph.status.headed import Limited, headed, started_count
from flowgraph.status.risks import risks_text
from flowgraph.status.text import CUT, cut_lines, status_text
from flowgraph.status.tops import Tops, top_of
from flowgraph.work_item import WorkItemRow

# The value of the option --board, taken by the format of status.
BOARD = "board"
# The columns, the buckets of the flow in their order; Removed stands apart from them.
COLUMNS = (BACKLOG_BUCKET, IN_PROGRESS_BUCKET, COMPLETED_BUCKET)
# The least width of a column, and the width of the terminal when it has none.
MIN_COLUMN = 20
NO_TERMINAL = 80
SEPARATOR = " | "


@dataclass(frozen=True)
class Column:
    """A column of the board: its heading and one cell a line."""

    heading: str
    cells: Sequence[str]


def narrow(width: int) -> str:
    """The line that says why a terminal of that width gets the list."""
    return f"board needs {_least()} columns, has {width}: as a list"


def _least() -> int:
    """The least width of the board: its columns and the separators between them."""
    return len(COLUMNS) * MIN_COLUMN + (len(COLUMNS) - 1) * len(SEPARATOR)


def _fit(text: str, size: int) -> str:
    """The text cut to the size, ending with `...` when it is longer."""
    return text if len(text) <= size else f"{text[: size - len(CUT)]}{CUT}"


def _line(cells: Sequence[str], size: int) -> str:
    """The cells of one line side by side, each cut and padded to the size; none after the last."""
    held = cells[: _last(cells)]
    return SEPARATOR.join(_fit(cell, size).ljust(size) for cell in held).rstrip()


def _last(cells: Sequence[str]) -> int:
    """How many cells of the line stand up to its last one that is not blank."""
    return max((at + 1 for at, cell in enumerate(cells) if cell), default=0)


def _cell(row: WorkItemRow | FeatureRow) -> str:
    """The cell of an item: its id and its title, the answer of a completed Risk between them."""
    answer = f"  {row.answer}" if isinstance(row, WorkItemRow) and row.answer else ""
    return f"{row.id}{answer}  {row.title}"


def _column(
    rows: Sequence[WorkItemRow | FeatureRow],
    bucket: str,
    tops: Tops,
    limited: Limited | None,
) -> Column:
    """The column of the bucket: its heading, the first items up to the top, then how many more."""
    states = dict(BUCKETS)[bucket]
    held = [row for row in rows if is_listed_in(row, bucket, states)]
    top = top_of(tops, bucket)
    shown = held if top is None else held[:top]
    cells = [_cell(row) for row in shown]
    if len(shown) < len(held):
        cells.append(f"... {len(held) - len(shown)} more")
    return Column(headed(bucket, len(held), limited), cells)


def board_text(
    rows: Iterable[WorkItemRow | FeatureRow],
    tops: Tops,
    width: int | None,
    started_most: int | None = None,
    inbox: Sequence[str] = (),
    risks: Sequence[WorkItemRow] = (),
) -> str:
    """The items by column, side by side: the heading of each, then one line an item.

    A column is a third of the width less the separators, a cell longer is cut with `...`; a
    column is filled from the top, the first items up to its top then `... N more`. Without a
    width the terminal is taken as 80 columns. Narrower than the board needs, the line that says
    why comes first, then the text status writes, cut to the width. The open Risks are the block
    Risks (n) above the columns, a line each cut to the width, as the list writes it.
    """
    listed = list(rows)
    size = NO_TERMINAL if width is None else width
    if size < _least():
        return f"{narrow(size)}\n" + cut_lines(
            status_text(listed, tops, inbox=inbox, started_most=started_most, risks=risks), size
        )
    limited = None if started_most is None else Limited(started_count(listed), started_most)
    columns = [_column(listed, bucket, tops, limited) for bucket in COLUMNS]
    each = (size - len(SEPARATOR) * (len(COLUMNS) - 1)) // len(COLUMNS)
    across = zip_longest(*([column.heading, *column.cells] for column in columns), fillvalue="")
    block = cut_lines(risks_text(risks, tops.risks), size)
    return block + "".join(f"{_line(cells, each)}\n" for cells in across)
