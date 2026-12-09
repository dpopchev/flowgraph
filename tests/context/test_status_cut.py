"""A status longer than the budget is cut to its headers and the item lines that fit (B-0120#2)."""

import pytest

from flowgraph.context import ContextBudgetError, session_text
from flowgraph.context.model import Budget

pytestmark = pytest.mark.view

ITEMS = [f"  S-000{n}  [] {'a title of some length ' * 3}\n" for n in (1, 2, 3)]
STATUS = "Backlog (3)\n" + "".join(ITEMS) + "In Progress (0)\n"


def closing(count: int) -> str:
    return f"... {count} more status lines: fgraph status\n"


def test_the_item_lines_that_fit_stay_whole_and_the_closing_counts_the_rest() -> None:
    budget = len("Backlog (3)\nIn Progress (0)\n") + len(ITEMS[0]) + len(closing(2))
    assert session_text(STATUS, [], [], [], [], 0, Budget(budget)) == (
        "Backlog (3)\n" + ITEMS[0] + "In Progress (0)\n" + closing(2)
    )


def test_a_budget_for_the_headers_and_the_closing_alone_prints_no_item() -> None:
    budget = len("Backlog (3)\nIn Progress (0)\n") + len(closing(3))
    assert session_text(STATUS, [], [], [], [], 0, Budget(budget)) == (
        "Backlog (3)\nIn Progress (0)\n" + closing(3)
    )


def test_a_budget_under_the_headers_and_the_closing_is_refused_naming_it() -> None:
    needed = len("Backlog (3)\nIn Progress (0)\n") + len(closing(3))
    with pytest.raises(ContextBudgetError, match=rf"give --budget {needed} or more$"):
        session_text(STATUS, [], [], [], [], 0, Budget(needed - 1))


def test_a_status_that_fits_is_given_whole() -> None:
    assert session_text(STATUS, [], [], [], [], 0, Budget(len(STATUS))) == STATUS
