"""The two words of a side, held once in flowgraph.side and read by every place that writes them."""

import argparse
import subprocess
import sys
from enum import Enum
from typing import Any, get_args

import pytest

from flowgraph.held.knowledge_file import KnowledgeFile
from flowgraph.knowledge.ends import SIDES
from flowgraph.mcp.moves import NoteArguments
from flowgraph.mcp.reads import KnowledgeArguments
from flowgraph.parser.amend import amend_command
from flowgraph.side import TermOf
from flowgraph.term.process import TermOf as TermOfTermPackage

pytestmark = pytest.mark.model

WORDS = ("project", "process")


def allowed(annotation: Any) -> tuple[str, ...]:
    """The words of the Enum in an optional annotation, None left out."""
    return tuple(
        member.value
        for part in get_args(annotation)
        if isinstance(part, type) and issubclass(part, Enum)
        for member in part
    )


def amend_side_choices() -> tuple[str, ...]:
    """The choices the amend command gives its --side, as argparse holds them."""
    amend = amend_command(argparse.ArgumentParser().add_subparsers())
    (side,) = (action for action in amend._actions if action.dest == "side")
    return tuple(side.choices or ())


def test_the_term_package_holds_the_side_type_of_the_one_home() -> None:
    assert TermOfTermPackage is TermOf


def test_the_two_words_of_the_term_side_are_the_words() -> None:
    assert tuple(side.value for side in TermOf) == WORDS


def test_the_knowledge_package_gives_the_two_words_of_the_one_home() -> None:
    assert SIDES == WORDS


@pytest.mark.parametrize(
    "annotation",
    [
        KnowledgeFile.model_fields["side"].annotation,
        KnowledgeArguments.model_fields["side"].annotation,
        NoteArguments.model_fields["side"].annotation,
    ],
    ids=["held-knowledge-file", "mcp-reads", "mcp-moves"],
)
def test_the_allowed_values_of_a_side_are_the_words_of_the_one_home(annotation: Any) -> None:
    assert allowed(annotation) == SIDES


def test_the_amend_side_choices_are_the_words_of_the_one_home() -> None:
    assert amend_side_choices() == SIDES


@pytest.mark.parametrize(
    "order",
    [
        "import flowgraph.knowledge; import flowgraph.term",
        "import flowgraph.term; import flowgraph.knowledge",
    ],
    ids=["knowledge-first", "term-first"],
)
def test_the_knowledge_and_the_term_package_import_in_either_order(order: str) -> None:
    done = subprocess.run([sys.executable, "-c", order], check=False)
    assert done.returncode == 0
