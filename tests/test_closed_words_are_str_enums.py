"""The sides, the categories, the kinds of a line and of a note, and the marks are each one StrEnum.

The member is the word, so a command built from it, as a line of an argv or a key of a file, is
the word itself.
"""

import json
from enum import StrEnum

import pytest

from flowgraph.knowledge import (
    DECISION,
    DEVIATION,
    FINDING,
    OPEN,
    STANDING,
    LineKind,
    LineMark,
    NoteKind,
    kind_name,
    mark_name,
)
from flowgraph.side import TermOf
from flowgraph.term.category import Category

pytestmark = pytest.mark.model


@pytest.mark.parametrize("words", [TermOf, Category, LineKind, NoteKind, LineMark])
def test_a_set_of_words_is_a_str_enum(words: type) -> None:
    assert issubclass(words, StrEnum)


def test_a_member_of_a_side_and_of_a_category_is_its_word_in_a_command_and_in_json() -> None:
    assert f"--side={TermOf.PROCESS}--category={Category.ACTOR}" == "--side=process--category=actor"
    assert json.dumps([TermOf.PROJECT, Category.RELATION]) == '["project", "relation"]'


def test_the_words_of_a_line_a_note_and_a_mark_are_in_the_order_the_record_lists_them() -> None:
    assert list(LineKind) == ["finding", "decision", "deviation"]
    assert list(NoteKind) == ["finding", "decision", "deviation", "progress"]
    assert list(LineMark) == ["standing", "open"]


def test_the_name_of_a_kind_and_of_a_mark_is_the_member_the_word_of_a_line_names() -> None:
    assert [kind_name(kind) for kind in (FINDING, DECISION, DEVIATION)] == list(LineKind)
    assert [mark_name(mark) for mark in (STANDING, OPEN)] == list(LineMark)
