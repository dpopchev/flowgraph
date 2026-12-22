"""The complexity of a work item is one Enum whose member is the word of its file."""

from enum import StrEnum

import pytest

from flowgraph.work_item import COMPLEXITIES, Complexity, ComplexityError, make_complexity
from flowgraph.work_item.held_file import ItemFile

pytestmark = pytest.mark.model

REFUSED = r"^--complexity 'huge' is none of low, medium, high$"


def test_the_complexity_is_an_enum_of_three_words_in_order() -> None:
    assert issubclass(Complexity, StrEnum)
    assert [member.value for member in Complexity] == ["low", "medium", "high"]
    assert tuple(Complexity) == COMPLEXITIES


@pytest.mark.parametrize("word", ["low", "medium", "high"])
def test_a_word_makes_the_member_of_that_name(word: str) -> None:
    assert make_complexity(word) is Complexity(word)


def test_a_word_that_is_none_of_them_is_refused_naming_the_three() -> None:
    with pytest.raises(ComplexityError, match=REFUSED):
        make_complexity("huge")


def test_the_held_file_reads_the_word_as_the_member() -> None:
    held = ItemFile.model_validate(
        {
            "id": "S-0001",
            "state": "backlog",
            "title": "t",
            "complexity": "medium",
            "created": "2026-01-01T10:00:00+00:00",
            "criterion": {"given": "a", "when": "b", "then": "c"},
        }
    )
    assert held.complexity is Complexity.MEDIUM
