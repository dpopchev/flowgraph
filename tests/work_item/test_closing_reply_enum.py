"""The answer of a closing is the one Enum Reply, and no module of the three keeps a Literal of
several words."""

import ast
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from flowgraph.criterion import Reply
from flowgraph.work_item.completed_file import VerifiedFile
from flowgraph.work_item.verification import make_verification

pytestmark = pytest.mark.model

SOURCE = Path(__file__).parents[2] / "src" / "flowgraph"
THREE = ("work_item/complexity.py", "work_item/verification.py", "criterion/model.py")
ON = datetime(2026, 1, 2, 9, 0, tzinfo=UTC)


def _wide_literals(path: Path) -> list[int]:
    """The lines of a Literal[...] of two or more members in a module."""
    found: list[int] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        match node:
            case ast.Subscript(value=ast.Name(id="Literal"), slice=ast.Tuple()):
                found.append(node.lineno)
    return found


@pytest.mark.parametrize("name", THREE)
def test_no_literal_of_several_words_is_left_in_the_module(name: str) -> None:
    assert _wide_literals(SOURCE / name) == []


@pytest.mark.parametrize("word", ["yes", "no"])
def test_the_file_of_a_closing_reads_the_word_as_the_member(word: str) -> None:
    held = VerifiedFile.model_validate({"answer": word, "text": "ran", "on": ON})
    assert held.answer is Reply(word)


def test_the_file_of_a_closing_refuses_another_word() -> None:
    with pytest.raises(ValidationError):
        VerifiedFile.model_validate({"answer": "maybe", "text": "ran", "on": ON})


def test_a_verification_keeps_the_member_given() -> None:
    assert make_verification(Reply.NO, "ran", ON).answer is Reply.NO
