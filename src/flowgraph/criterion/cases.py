"""The form Cases of a criterion: a Given, a When and the cases that take the place of the Then."""

from collections.abc import Sequence
from dataclasses import dataclass

from flowgraph.criterion.blank import said
from flowgraph.criterion.part import CriterionPart

# The least number of cases a Then stated in cases holds.
LEAST_CASES = 2


@dataclass(frozen=True)
class Case:
    """One case of a Then: the input the When is run with and the output that follows."""

    input: str
    output: str


@dataclass(frozen=True)
class Cases:
    """The criterion of a Story whose Then is stated as cases, each an input and its output.

    Built only by make_cases: a Given and a When that say something, and LEAST_CASES cases or
    more, each an input and an output of one line.
    """

    given: str
    when: str
    cases: tuple[Case, ...]


class CasesError(ValueError):
    """A Then stated in fewer cases than LEAST_CASES, or a case part of several lines."""


def _on_one_line(part: str, text: str) -> str:
    """The text of the part, which must say something in one line; raises EmptyPartError naming
    the part when it is blank and CasesError when it holds several lines."""
    said(part, text)
    if len(text.strip().splitlines()) > 1:
        raise CasesError(f"{part} takes one line")
    return text


def make_cases(given: str, when: str, cases: Sequence[tuple[str, str]]) -> Cases:
    """The criterion of a Story whose Then is stated as the (input, output) cases given, in order.

    Raises EmptyPartError naming the given, the when, `case N input` or `case N output` when it
    is blank, and CasesError when a case part holds several lines or fewer than LEAST_CASES
    cases are given.
    """
    stated = Cases(
        said(CriterionPart.GIVEN, given),
        said(CriterionPart.WHEN, when),
        tuple(
            Case(
                _on_one_line(f"case {number} input", each_input),
                _on_one_line(f"case {number} output", each_output),
            )
            for number, (each_input, each_output) in enumerate(cases, start=1)
        ),
    )
    if len(stated.cases) < LEAST_CASES:
        raise CasesError(
            f"a Then stated in cases takes {LEAST_CASES} cases or more, not {len(stated.cases)}"
        )
    return stated
