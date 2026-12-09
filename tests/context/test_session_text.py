"""The session text of a context: the status, the term names, the standing and the open lines."""

import pytest

from flowgraph.context import ContextBudgetError, session_text
from flowgraph.context.model import Budget

pytestmark = pytest.mark.view

STATUS = "status line\n"
PROJECT = ["agent", "brief"]
PROCESS = ["backlog"]
TERMS = "project: agent, brief\nprocess: backlog\n"
STANDING = ["standing one\n", "standing two\n", "standing six\n"]
QUESTIONS = ["first question\n", "second question\n"]


def closing_open(count: int) -> str:
    return f"... {count} more: fgraph knowledge --live\n"


def closing_status(count: int) -> str:
    return f"... {count} more status lines: fgraph status\n"


def closing_standing(count: int) -> str:
    return f"... {count} more standing lines: fgraph knowledge --live --mark standing\n"


def closing_terms(count: int) -> str:
    return f"... {count} more terms: fgraph terms\n"


def test_a_budget_that_holds_everything_gives_every_section_whole() -> None:
    assert session_text(STATUS, PROJECT, PROCESS, STANDING, QUESTIONS, 0, Budget(1000)) == (
        STATUS + TERMS + "".join(STANDING) + "".join(QUESTIONS)
    )


def test_the_standing_lines_take_at_most_half_of_what_remains_and_name_the_rest() -> None:
    budget = len(STATUS + TERMS) + 2 * len(STANDING[0]) + 2 * len(closing_standing(2))
    assert session_text(STATUS, PROJECT, PROCESS, STANDING, [], 0, Budget(budget)) == (
        STATUS + TERMS + STANDING[0] + closing_standing(2)
    )


def test_a_term_line_that_does_not_fit_is_left_out_and_its_names_are_counted() -> None:
    budget = len(STATUS) + len(closing_terms(3))
    assert session_text(STATUS, PROJECT, PROCESS, [], [], 0, Budget(budget)) == (
        STATUS + closing_terms(3)
    )


def test_the_open_lines_take_what_is_left_and_the_others_are_counted() -> None:
    budget = len(STATUS) + len(QUESTIONS[0]) + len(closing_open(3))
    assert session_text(STATUS, [], [], [], QUESTIONS, 2, Budget(budget)) == (
        STATUS + QUESTIONS[0] + closing_open(3)
    )


def test_without_terms_or_standing_lines_the_text_is_the_status_and_the_questions() -> None:
    assert session_text(STATUS, [], [], [], QUESTIONS, 0, Budget(1000)) == (
        STATUS + "".join(QUESTIONS)
    )


def test_the_text_is_never_longer_than_the_budget() -> None:
    text = session_text(STATUS, PROJECT, PROCESS, STANDING, QUESTIONS, 2, Budget(200))
    assert len(text) <= 200


def test_a_budget_under_the_status_and_its_closing_lines_is_refused_naming_the_number() -> None:
    status = "Backlog (1)\n  S-0001  [] " + "a title " * 10 + "\n"
    others = len(closing_terms(3)) + len(closing_standing(3)) + len(closing_open(2))
    needed = len("Backlog (1)\n") + len(closing_status(1)) + others
    with pytest.raises(
        ContextBudgetError,
        match=(
            rf"^the budget of 5 characters is under the {needed} the status and its closing "
            rf"line take: give --budget {needed} or more$"
        ),
    ):
        session_text(status, PROJECT, PROCESS, STANDING, QUESTIONS, 0, Budget(5))


def test_the_open_lines_all_fit_and_the_closing_line_counts_the_others() -> None:
    assert session_text(STATUS, [], [], [], QUESTIONS, 2, Budget(1000)) == (
        STATUS + "".join(QUESTIONS) + closing_open(2)
    )


def test_a_question_after_one_that_does_not_fit_is_not_taken() -> None:
    questions = ["a long first question\n", "q\n"]
    budget = len(STATUS) + len("q\n") + len(closing_open(2))
    assert session_text(STATUS, [], [], [], questions, 0, Budget(budget)) == (
        STATUS + closing_open(2)
    )
