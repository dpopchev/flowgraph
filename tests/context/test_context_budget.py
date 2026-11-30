"""The budget of a context: a whole number of characters, 1 or more."""

import pytest

from flowgraph.context import Budget, ContextBudgetError, make_budget

pytestmark = pytest.mark.model


def test_ten_thousand_is_the_budget_ten_thousand() -> None:
    assert make_budget("10000") == Budget(10000)


@pytest.mark.parametrize("text", ["0", "-1", "1.5", "many", ""])
def test_a_text_that_is_no_whole_number_of_one_or_more_is_refused(text: str) -> None:
    with pytest.raises(
        ContextBudgetError,
        match=rf"^the budget is {text!r}: give a whole number of 1 or more$",
    ):
        make_budget(text)
