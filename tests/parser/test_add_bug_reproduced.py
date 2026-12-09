"""The options --steps and --seen-on of add bug: both required, free text, none defaulted."""

import argparse

import pytest

from flowgraph.criterion import EmptyPartError, Reproduced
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


@pytest.mark.parametrize(
    ("steps", "seen_on", "part"), [(" ", "v", "steps"), ("s", "\n", "seen_on")]
)
def test_a_blank_text_is_refused_naming_the_part(steps: str, seen_on: str, part: str) -> None:
    args = parsed([*BASE, "--steps", steps, "--seen-on", seen_on])
    with pytest.raises(EmptyPartError, match=rf"^{part} is empty$"):
        criterion_added(args)
