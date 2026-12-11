"""The line a landing prints of the criterion to run on main at its commit."""

from typing import assert_never

from flowgraph.criterion.cases import Cases
from flowgraph.criterion.comparison import Chosen, Comparison
from flowgraph.criterion.failing import Failing
from flowgraph.criterion.model import Answer, Criterion, Defect, Hypothesis, Reproduced, Scenario
from flowgraph.criterion.rules import Rules

# The word a run line opens with, before the criterion to run.
RUN = "run: "


def _on_one_line(text: str) -> str:
    """The text with every run of blanks, its line breaks included, as one space."""
    return " ".join(text.split())


def run_line(criterion: Criterion) -> str:
    """The run lines of the criterion, or the empty text for none.

    A Scenario is run as its When and its Then, a Bug as its expected; Rules have one line per
    rule, `run: WHEN -> RULE`, and Cases one per case, `run: WHEN with INPUT -> OUTPUT`; a
    hypothesis and a comparison have none.
    """
    match criterion:
        case Scenario():
            return f"{RUN}{_on_one_line(criterion.when)} -> {_on_one_line(criterion.then)}\n"
        case Rules():
            return "".join(
                f"{RUN}{_on_one_line(criterion.when)} -> {_on_one_line(rule)}\n"
                for rule in criterion.rules
            )
        case Cases():
            return "".join(
                f"{RUN}{_on_one_line(criterion.when)} with {_on_one_line(case.input)}"
                f" -> {_on_one_line(case.output)}\n"
                for case in criterion.cases
            )
        case Defect() | Reproduced() | Failing():
            return f"{RUN}{_on_one_line(criterion.expected)}\n"
        case Hypothesis() | Answer() | Comparison() | Chosen():
            return ""
        case _ as unreachable:
            assert_never(unreachable)
