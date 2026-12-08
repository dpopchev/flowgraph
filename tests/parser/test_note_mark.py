"""The option --mark of note: the one word that sets the mark, none when it is not given."""

import pytest

from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.edge

NOTE = ["note", "S-0001", "--finding", "t"]


def parsed(argv: list[str]) -> object:
    """The mark of the arguments of the command line, parsed."""
    return build_command_line().parser.parse_args(argv).mark


def test_a_note_with_mark_standing_has_the_mark_standing() -> None:
    assert parsed([*NOTE, "--mark", "standing"]) == "standing"


def test_a_note_with_mark_open_has_the_mark_open() -> None:
    assert parsed([*NOTE, "--mark", "open"]) == "open"


def test_a_note_with_no_mark_has_none() -> None:
    assert parsed(NOTE) is None


@pytest.mark.parametrize("option", ["--standing", "--open"])
def test_the_options_that_were_the_marks_are_refused_by_the_command_line(option: str) -> None:
    with pytest.raises(SystemExit):
        parsed([*NOTE, option])
