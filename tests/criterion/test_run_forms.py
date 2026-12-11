"""The run lines of a Then stated in invariants, one per invariant, and in cases, one per case."""

import pytest

from flowgraph.criterion import make_cases, make_invariants, run_line

pytestmark = pytest.mark.model

INVARIANTS = make_invariants("a state", "an action", ["one invariant", "another invariant"])
PAIRS = [("one input", "one output"), ("another input", "another output")]
CASES = make_cases("a state", "an action", PAIRS)


def test_a_then_in_invariants_is_run_as_one_line_per_invariant() -> None:
    assert run_line(INVARIANTS) == (
        "run: an action -> one invariant\nrun: an action -> another invariant\n"
    )


def test_a_then_in_cases_is_run_as_one_line_per_case() -> None:
    assert run_line(CASES) == (
        "run: an action with one input -> one output\n"
        "run: an action with another input -> another output\n"
    )


def test_an_invariant_over_two_lines_is_printed_on_one_line() -> None:
    invariants = make_invariants(
        "a state", "an action", ["one invariant\n  over two lines", "another invariant"]
    )
    assert run_line(invariants) == (
        "run: an action -> one invariant over two lines\nrun: an action -> another invariant\n"
    )


def test_a_case_output_with_a_tab_is_printed_on_one_line() -> None:
    cases = make_cases("a state", "an action", [("one input", "one\toutput "), ("another", "x")])
    assert run_line(cases).splitlines()[0] == "run: an action with one input -> one output"


def test_each_run_line_of_invariants_ends_with_one_newline() -> None:
    assert run_line(INVARIANTS).count("\n") == 2
