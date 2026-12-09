"""The context a session start reads, cut to a budget of characters; pure, it reads no record.

It holds the status, the open questions and how many live lines are left to
fgraph knowledge --live (S-0183, the decision of 2026-11-30).
"""

from collections.abc import Callable, Sequence
from typing import NewType

Budget = NewType("Budget", int)

# The closing line: how many live lines are left out, and the command that lists them.
MORE = "... {count} more: fgraph knowledge --live\n"
# The closing lines of the term names and of the standing lines left out, and their commands.
TERMS_MORE = "... {count} more terms: fgraph terms\n"
STANDING_MORE = "... {count} more standing lines: fgraph knowledge --live --mark standing\n"
# The closing line of the status: how many item lines are left out, and the command that lists them.
STATUS_MORE = "... {count} more status lines: fgraph status\n"


class ContextBudgetError(ValueError):
    """A budget that is no whole number of 1 or more, or under what the status takes."""


def make_budget(text: str) -> Budget:
    """The budget of characters, a whole number of 1 or more.

    Raises ContextBudgetError for any other text.
    """
    if not (text.isascii() and text.isdigit() and int(text) >= 1):
        raise ContextBudgetError(f"the budget is {text!r}: give a whole number of 1 or more")
    return Budget(int(text))


def _closing(count: int) -> str:
    """The closing line for that many live lines left out; none when count is 0."""
    return MORE.format(count=count) if count else ""


def _more(template: str, count: int) -> str:
    """The closing line of a section for that many lines left out; none when count is 0."""
    return template.format(count=count) if count else ""


def _fit(
    lines: Sequence[str],
    weights: Sequence[int],
    extra: int,
    used: int,
    limit: int,
    more: Callable[[int], str],
) -> int:
    """How many lines, taken in order, fit the limit with the closing line of those left out.

    A line weighs its count of names; extra counts lines left out that are in no line here.
    The first line that does not fit ends the count.
    """
    left = sum(weights) + extra
    taken = 0
    for line, weight in zip(lines, weights, strict=True):
        after = left - weight
        if used + len(line) + len(more(after)) > limit:
            break
        used += len(line)
        left = after
        taken += 1
    return taken


def _least_status(status: str) -> int:
    """The least the status takes: itself, or cut to its headers and the closing of all items."""
    lines = status.splitlines(keepends=True)
    items = sum(line[:1].isspace() for line in lines)
    cut = sum(len(line) for line in lines if not line[:1].isspace()) + len(
        _more(STATUS_MORE, items)
    )
    return min(len(status), cut)


def _cut_status(status: str, limit: int) -> str:
    """The status whole where it fits the limit, else its headers and the item lines that fit.

    An unindented line is a header and stays; an indented line is an item, kept whole in order
    until one does not fit with the closing line of those left out, which ends the cut.
    """
    if len(status) <= limit:
        return status
    lines = status.splitlines(keepends=True)
    is_item = [line[:1].isspace() for line in lines]
    left = sum(is_item)
    used = sum(len(line) for line, item in zip(lines, is_item, strict=True) if not item)
    kept: list[str] = []
    open_ = True
    for line, item in zip(lines, is_item, strict=True):
        if not item:
            kept.append(line)
        elif open_ and used + len(line) + len(_more(STATUS_MORE, left - 1)) <= limit:
            used += len(line)
            left -= 1
            kept.append(line)
        else:
            open_ = False
    return "".join(kept) + _more(STATUS_MORE, left)


def session_text(
    status: str,
    project: Sequence[str],
    process: Sequence[str],
    standing: Sequence[str],
    questions: Sequence[str],
    others: int,
    budget: Budget,
) -> str:
    """The status, the term names by kind, the standing lines, then the open lines, under budget.

    The term names take the first room, the standing lines at most half of what then remains,
    the open lines all the rest. Each section that leaves lines out ends in its own closing line;
    the open lines' closing counts the others too. Raises ContextBudgetError when the status and
    the headers of the status and every closing line for all lines left out pass the budget.
    A status over the budget is cut to its headers and the item lines that fit.
    """
    kinds = [
        (f"{label}: {', '.join(names)}\n", len(names))
        for label, names in (("project", project), ("process", process))
        if names
    ]
    term_lines = [line for line, _ in kinds]
    weights = [weight for _, weight in kinds]
    all_terms = _more(TERMS_MORE, sum(weights))
    all_standing = _more(STANDING_MORE, len(standing))
    all_open = _closing(len(questions) + others)
    others_out = len(all_terms) + len(all_standing) + len(all_open)
    needed = _least_status(status) + others_out
    if needed > budget:
        raise ContextBudgetError(
            f"the budget of {budget} characters is under the {needed} the status and its "
            f"closing line take: give --budget {needed} or more"
        )
    status = _cut_status(status, budget - others_out)
    open_reserve = len(all_open)
    standing_reserve = len(all_standing)
    n_terms = _fit(
        term_lines,
        weights,
        0,
        len(status),
        budget - standing_reserve - open_reserve,
        lambda count: _more(TERMS_MORE, count),
    )
    terms_out = "".join(term_lines[:n_terms]) + _more(TERMS_MORE, sum(weights[n_terms:]))
    used = len(status) + len(terms_out)
    half = (budget - used) // 2
    n_standing = _fit(
        standing,
        [1] * len(standing),
        0,
        used,
        min(budget - open_reserve, used + half),
        lambda count: _more(STANDING_MORE, count),
    )
    standing_out = "".join(standing[:n_standing]) + _more(STANDING_MORE, len(standing) - n_standing)
    used += len(standing_out)
    n_open = _fit(
        questions,
        [1] * len(questions),
        others,
        used,
        budget,
        _closing,
    )
    open_out = "".join(questions[:n_open]) + _closing(len(questions) - n_open + others)
    return status + terms_out + standing_out + open_out
