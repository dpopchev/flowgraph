"""The context a session start reads, cut to a budget of characters; pure, it reads no record.

It holds the status, the open questions and how many live lines are left to
fgraph knowledge --live (S-0183, the decision of 2026-11-30).
"""

from collections.abc import Sequence
from typing import NewType

Budget = NewType("Budget", int)

# The closing line: how many live lines are left out, and the command that lists them.
MORE = "... {count} more: fgraph knowledge --live\n"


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


def context_text(status: str, questions: Sequence[str], others: int, budget: Budget) -> str:
    """The status, then the first questions that fit the budget, then the closing line.

    Each question is a whole line ending with its newline, in the order given and none passed
    over: the first that does not fit ends the list. The closing line counts the questions left
    out and others; it is missing when that count is 0. Raises ContextBudgetError when the status
    and the closing line for every question left out pass the budget.
    """
    needed = len(status) + len(_closing(len(questions) + others))
    if needed > budget:
        raise ContextBudgetError(
            f"the budget of {budget} characters is under the {needed} the status and its "
            f"closing line take: give --budget {needed} or more"
        )
    taken: list[str] = []
    used = len(status)
    for question in questions:
        left = len(questions) - len(taken) - 1 + others
        if used + len(question) + len(_closing(left)) > budget:
            break
        taken.append(question)
        used += len(question)
    return status + "".join(taken) + _closing(len(questions) - len(taken) + others)
