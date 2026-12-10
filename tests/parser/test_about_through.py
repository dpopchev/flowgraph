"""The option --through of about: what is reached through several edges, in place of the links."""

import pytest

from flowgraph.parser import build_command_line, help_asked

pytestmark = pytest.mark.edge


def through_of(argv: list[str]) -> bool:
    """Whether the arguments of the command line ask for what is reached through edges."""
    return build_command_line().parser.parse_args(argv).through


def test_about_with_through_asks_for_it() -> None:
    assert through_of(["about", "S-0001", "--through"]) is True


def test_about_alone_does_not() -> None:
    assert through_of(["about", "S-0001"]) is False


def test_the_help_of_through_says_what_it_answers_of_a_term() -> None:
    command_line = build_command_line()
    help_ = help_asked(["about", "--help"], command_line) or ""
    assert "of a term, the live lines that are not open about it" in " ".join(help_.split())
