"""The run lines of a Then stated in rules, one per rule, and in cases, one per case."""

import pytest

from flowgraph.criterion import make_cases, make_rules, run_line

pytestmark = pytest.mark.model

RULES = make_rules("a state", "an action", ["one rule", "another rule"])
PAIRS = [("one input", "one output"), ("another input", "another output")]
CASES = make_cases("a state", "an action", PAIRS)


def test_a_then_in_rules_is_run_as_one_line_per_rule() -> None:
    assert run_line(RULES) == "run: an action -> one rule\nrun: an action -> another rule\n"


def test_a_then_in_cases_is_run_as_one_line_per_case() -> None:
    assert run_line(CASES) == (
        "run: an action with one input -> one output\n"
        "run: an action with another input -> another output\n"
    )


def test_a_rule_over_two_lines_is_printed_on_one_line() -> None:
    rules = make_rules("a state", "an action", ["one rule\n  over two lines", "another rule"])
    assert run_line(rules) == (
        "run: an action -> one rule over two lines\nrun: an action -> another rule\n"
    )


def test_a_case_output_with_a_tab_is_printed_on_one_line() -> None:
    cases = make_cases("a state", "an action", [("one input", "one\toutput "), ("another", "x")])
    assert run_line(cases).splitlines()[0] == "run: an action with one input -> one output"


def test_each_run_line_of_rules_ends_with_one_newline() -> None:
    assert run_line(RULES).count("\n") == 2
