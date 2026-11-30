"""The text of a context: the status, the questions that fit and the closing line."""

import pytest

from flowgraph.context import ContextBudgetError, context_text
from flowgraph.context.model import Budget

pytestmark = pytest.mark.view

STATUS = "status line\n"
QUESTIONS = ["first question\n", "second question\n", "third question\n"]


def closing(count: int) -> str:
    return f"... {count} more: fgraph knowledge --live\n"


def test_a_budget_that_holds_everything_gives_the_status_and_every_question() -> None:
    assert context_text(STATUS, QUESTIONS, 0, Budget(1000)) == STATUS + "".join(QUESTIONS)


def test_others_are_counted_in_the_closing_line() -> None:
    assert context_text(STATUS, QUESTIONS, 2, Budget(1000)) == (
        STATUS + "".join(QUESTIONS) + closing(2)
    )


def test_a_budget_that_holds_one_question_of_three_gives_it_and_the_closing_line() -> None:
    budget = len(STATUS) + len(QUESTIONS[0]) + len(closing(4))
    assert context_text(STATUS, QUESTIONS, 2, Budget(budget)) == (
        STATUS + QUESTIONS[0] + closing(4)
    )


def test_the_question_after_the_first_that_does_not_fit_is_not_taken() -> None:
    questions = ["a long first question\n", "q\n"]
    budget = len(STATUS) + len("q\n") + len(closing(2))
    assert context_text(STATUS, questions, 0, Budget(budget)) == STATUS + closing(2)


def test_the_text_is_never_longer_than_the_budget() -> None:
    budget = len(STATUS) + len(QUESTIONS[0]) + len(closing(2))
    assert len(context_text(STATUS, QUESTIONS, 0, Budget(budget))) <= budget


def test_a_budget_that_holds_the_status_and_the_closing_line_alone_gives_no_question() -> None:
    budget = len(STATUS) + len(closing(3))
    assert context_text(STATUS, QUESTIONS, 0, Budget(budget)) == STATUS + closing(3)


def test_a_budget_under_the_status_and_the_closing_line_is_refused_naming_both_numbers() -> None:
    needed = len(STATUS) + len(closing(3))
    with pytest.raises(
        ContextBudgetError,
        match=(
            rf"^the budget of 5 characters is under the {needed} the status and its closing "
            rf"line take: give --budget {needed} or more$"
        ),
    ):
        context_text(STATUS, QUESTIONS, 0, Budget(5))
