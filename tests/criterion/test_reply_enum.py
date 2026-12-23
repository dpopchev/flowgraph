"""The yes or no of a Spike is one Enum whose member is the word of its file."""

from enum import StrEnum

import pytest
from pydantic import ValidationError

from flowgraph.criterion import (
    Answer,
    Hypothesis,
    Reply,
    criterion_parts,
    make_decision,
    settled_criterion,
)
from flowgraph.held.criterion_file import AnswerFile

pytestmark = pytest.mark.model


def test_the_reply_is_an_enum_of_yes_and_no() -> None:
    assert issubclass(Reply, StrEnum)
    assert [member.value for member in Reply] == ["yes", "no"]


@pytest.mark.parametrize("word", ["yes", "no"])
def test_settled_holds_the_member_of_the_word_given(word: str) -> None:
    decision = make_decision("it is so", word)
    answered = settled_criterion(Hypothesis("is it so?"), decision, "Q-0001")
    assert isinstance(answered, Answer)
    assert answered.answer is Reply(word)


@pytest.mark.parametrize("word", ["yes", "no"])
def test_the_file_holds_the_word_as_the_member_and_the_parts_as_a_plain_text(
    word: str,
) -> None:
    held = AnswerFile.model_validate({"hypothesis": "is it so?", "decision": "so", "answer": word})
    assert held.answer is Reply(word)
    written = criterion_parts(Answer("is it so?", "so", Reply(word)))["answer"]
    assert type(written) is str
    assert written == word


def test_a_file_with_another_word_is_refused() -> None:
    with pytest.raises(ValidationError):
        AnswerFile.model_validate({"hypothesis": "h", "decision": "d", "answer": "maybe"})
