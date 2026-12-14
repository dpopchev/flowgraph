"""The option --test of add bug: the id of a failing test, one of --steps and --test."""

import argparse

import pytest

from flowgraph.criterion import Failing, FailingTestError
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added

pytestmark = pytest.mark.edge

BASE = ["add", "bug", "a title", "--observed", "o", "--expected", "e", "--seen-on", "0.58.0"]


def parsed(argv: list[str]) -> argparse.Namespace:
    """The arguments of the command line, parsed."""
    return build_command_line().parser.parse_args(argv)


def test_an_add_with_a_test_files_a_failing() -> None:
    args = parsed([*BASE, "--test", "tests/x.py::test_y"])
    assert criterion_added(args) == Failing("o", "e", "tests/x.py::test_y", "0.58.0")


def test_an_add_with_steps_and_a_test_exits_2_naming_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as refused:
        parsed([*BASE, "--test", "t.py::n", "--steps", "s"])
    assert (refused.value.code, "argument --steps: not allowed with argument --test") == (
        2,
        capsys.readouterr().err.splitlines()[-1].split(": error: ")[-1],
    )


def test_an_add_with_neither_exits_2_naming_both(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as refused:
        parsed(BASE)
    assert (refused.value.code, "one of the arguments --steps --test is required") == (
        2,
        capsys.readouterr().err.splitlines()[-1].split(": error: ")[-1],
    )


def test_a_malformed_id_is_refused_with_its_form() -> None:
    args = parsed([*BASE, "--test", "tests/x.py"])
    with pytest.raises(FailingTestError, match=r"^a test is PATH::NAME on one line, not "):
        criterion_added(args)
