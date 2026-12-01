"""The option --through of about: what is reached through several edges, in place of the links."""

import pytest

from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.edge


def through_of(argv: list[str]) -> bool:
    """Whether the arguments of the command line ask for what is reached through edges."""
    return build_command_line().parser.parse_args(argv).through


def test_about_with_through_asks_for_it() -> None:
    assert through_of(["about", "S-0001", "--through"]) is True


def test_about_alone_does_not() -> None:
    assert through_of(["about", "S-0001"]) is False
