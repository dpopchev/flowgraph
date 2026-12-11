"""The help of --decision in land and complete: what answers a Spike's hypothesis or its options."""

import argparse

import pytest

from flowgraph.parser import build_command_line

pytestmark = pytest.mark.view

DECISION_HELP = "what answers its hypothesis or options, of a Spike"
OLD_HELP = "what answers the hypothesis, of a Spike"


def help_of(name: str) -> str:
    """The help a command prints, its line breaks folded into one space."""
    parser = build_command_line().parser
    subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return " ".join(subparsers.choices[name].format_help().split())


@pytest.mark.parametrize("name", ["land", "complete"])
def test_decision_help_names_a_hypothesis_or_its_options(name: str) -> None:
    """The line of --decision says a Spike's decision answers its hypothesis or its options."""
    assert DECISION_HELP in help_of(name)


@pytest.mark.parametrize("name", ["land", "complete"])
def test_decision_help_drops_the_hypothesis_alone(name: str) -> None:
    """The old line, which says the decision answers the hypothesis alone, is gone."""
    assert OLD_HELP not in help_of(name)
