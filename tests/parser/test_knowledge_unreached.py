"""The option --unreached of knowledge: the unreached standing lines; knowledge alone lists all."""

import pytest

from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.edge


def unreached_of(argv: list[str]) -> bool:
    """Whether the arguments of the command line ask for the unreached lines alone."""
    return build_command_line().parser.parse_args(argv).unreached


def test_knowledge_with_unreached_asks_for_the_unreached_lines() -> None:
    assert unreached_of(["knowledge", "--unreached"]) is True


def test_knowledge_alone_does_not_ask_for_the_unreached_lines() -> None:
    assert unreached_of(["knowledge"]) is False
