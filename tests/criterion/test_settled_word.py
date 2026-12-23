"""The answer of a Spike: settled keeps a yes or no and refuses any other word it is given."""

import pytest

from flowgraph.criterion import (
    Answer,
    DecisionError,
    Hypothesis,
    Reply,
    make_decision,
    settled_criterion,
)

pytestmark = pytest.mark.model


@pytest.mark.parametrize("answer", ["yes", "no"])
def test_settled_keeps_the_yes_or_no_given_as_the_answer(answer: Reply) -> None:
    decision = make_decision("it is so", answer)
    assert settled_criterion(Hypothesis("is it so?"), decision, "Q-0001") == Answer(
        "is it so?", "it is so", answer
    )


@pytest.mark.parametrize("answer", ["maybe", "Yes", "y"])
def test_settled_refuses_a_word_other_than_yes_or_no(answer: str) -> None:
    decision = make_decision("it is so", answer)
    with pytest.raises(DecisionError, match=r"^Q-0001 is completed with its answer: yes or no$"):
        settled_criterion(Hypothesis("is it so?"), decision, "Q-0001")
