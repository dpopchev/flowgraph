"""The options --steps and --seen-on of add bug: both required, free text, none defaulted."""

import argparse

import pytest

from flowgraph.criterion import EmptyPartError, Reproduced
from flowgraph.criterion.seen_on import SeenOnError
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added

pytestmark = pytest.mark.edge

BASE = ["add", "bug", "a title", "--observed", "o", "--expected", "e"]
BOTH = ["--steps", "fgraph init; fgraph show X-1", "--seen-on", "fgraph 0.37.0"]


def parsed(argv: list[str]) -> argparse.Namespace:
    """The arguments of the command line, parsed."""
    return build_command_line().parser.parse_args(argv)


@pytest.mark.parametrize(
    ("given", "left_out"),
    [
        (["--steps", "s"], "--seen-on"),
        (["--seen-on", "v"], "--steps"),
        ([], "--steps"),
    ],
    ids=["no-seen-on", "no-steps", "neither"],
)
def test_an_add_with_an_option_left_out_exits_2_naming_it(
    given: list[str], left_out: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as refused:
        parsed([*BASE, *given])
    assert (refused.value.code, left_out in capsys.readouterr().err) == (2, True)


def test_an_add_with_both_files_a_reproduced() -> None:
    args = parsed([*BASE, *BOTH])
    assert criterion_added(args) == Reproduced(
        "o", "e", "fgraph init; fgraph show X-1", "fgraph 0.37.0"
    )


def test_a_blank_steps_is_refused_naming_the_part() -> None:
    args = parsed([*BASE, "--steps", " ", "--seen-on", "0.58.0"])
    with pytest.raises(EmptyPartError, match=r"^steps is empty$"):
        criterion_added(args)


@pytest.mark.parametrize(("steps", "seen_on"), [("s", "\n")])
def test_a_seen_on_that_is_no_form_is_refused_with_the_line_of_the_two_forms(
    steps: str, seen_on: str
) -> None:
    args = parsed([*BASE, "--steps", steps, "--seen-on", seen_on])
    with pytest.raises(SeenOnError) as refused:
        criterion_added(args)
    assert str(refused.value) == (
        "--seen-on takes a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a commit sha of 7 to 40 "
        f"hex digits, not '{seen_on}'"
    )
