"""The help of --answer in land and complete: a yes or no of a hypothesis, or an option."""

import argparse

import pytest

from flowgraph.parser import build_command_line

pytestmark = pytest.mark.view

ANSWER_HELP = "the yes or no of a hypothesis, or one of its options"
OLD_HELP = "the yes or no of the hypothesis, of a Spike"


def help_of(name: str) -> str:
    """The help a command prints, its line breaks folded into one space."""
    parser = build_command_line().parser
    subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return " ".join(subparsers.choices[name].format_help().split())


@pytest.mark.parametrize("name", ["land", "complete"])
def test_answer_help_names_a_hypothesis_or_its_options(name: str) -> None:
    """The line of --answer says a Spike's answer is a yes or no, or one of its options."""
    assert ANSWER_HELP in help_of(name)


@pytest.mark.parametrize("name", ["land", "complete"])
def test_answer_help_drops_the_yes_or_no_alone(name: str) -> None:
    """The old line, which says the answer is the yes or no of the hypothesis alone, is gone."""
    assert OLD_HELP not in help_of(name)
