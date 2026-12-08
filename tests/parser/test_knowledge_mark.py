"""The option --mark of knowledge: one option that takes the word of the mark, as note does."""

import pytest

from flowgraph.parser.arguments import build_command_line

pytestmark = pytest.mark.edge


def mark_of(argv: list[str]) -> str | None:
    """The mark the arguments of the command line ask the list to be narrowed to."""
    return build_command_line().parser.parse_args(argv).mark


@pytest.mark.parametrize("word", ["standing", "open"])
def test_knowledge_with_a_mark_asks_for_the_lines_of_that_mark(word: str) -> None:
    assert mark_of(["knowledge", "--mark", word]) == word


def test_knowledge_alone_asks_for_no_mark() -> None:
    assert mark_of(["knowledge"]) is None
