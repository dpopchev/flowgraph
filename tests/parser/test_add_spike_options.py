"""The options --option and --measure of add spike: one of --hypothesis and --option."""

import argparse

import pytest

from flowgraph.criterion import Comparison, ComparisonError, Hypothesis
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added

pytestmark = pytest.mark.edge

BASE = ["add", "spike", "a title"]


def parsed(argv: list[str]) -> argparse.Namespace:
    """The arguments of the command line, parsed."""
    return build_command_line().parser.parse_args(argv)


def _refused(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[object, str]:
    """The exit code and the message of the last error line of the parse of a refused argv."""
    with pytest.raises(SystemExit) as refused:
        parsed(argv)
    return refused.value.code, capsys.readouterr().err.splitlines()[-1].split(": error: ")[-1]


def test_an_add_with_options_and_a_measure_files_a_comparison() -> None:
    args = parsed([*BASE, "--option", "A", "--option", "B", "--measure", "M"])
    assert criterion_added(args) == Comparison(("A", "B"), ("M",))


def test_an_add_with_a_hypothesis_files_a_question_as_before() -> None:
    assert criterion_added(parsed([*BASE, "--hypothesis", "is it so?"])) == Hypothesis("is it so?")


def test_an_add_with_a_hypothesis_and_an_option_exits_2_naming_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = [*BASE, "--hypothesis", "is it so?", "--option", "A"]
    assert _refused(argv, capsys) == (
        2,
        "argument --option: not allowed with argument --hypothesis",
    )


def test_an_add_with_neither_exits_2_naming_both(capsys: pytest.CaptureFixture[str]) -> None:
    assert _refused(BASE, capsys) == (2, "one of the arguments --hypothesis --option is required")


def test_a_measure_with_a_hypothesis_is_refused() -> None:
    args = parsed([*BASE, "--hypothesis", "is it so?", "--measure", "M"])
    with pytest.raises(ComparisonError, match=r"^--measure goes with --option, not --hypothesis$"):
        criterion_added(args)
