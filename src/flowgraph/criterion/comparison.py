"""The form Comparison of the hypothesis of a Spike: options compared on measures."""

from collections.abc import Sequence
from dataclasses import dataclass

from flowgraph.criterion.blank import said

# The least number of options a comparison holds.
LEAST_OPTIONS = 2

# The least number of measures a comparison holds.
LEAST_MEASURES = 1


@dataclass(frozen=True)
class Comparison:
    """The criterion of a Spike stated as the options it compares on its measures.

    Built only by make_comparison: LEAST_OPTIONS options or more, each given once, and
    LEAST_MEASURES measures or more, every part one line that says something.
    """

    options: tuple[str, ...]
    measures: tuple[str, ...]


@dataclass(frozen=True)
class Chosen:
    """The criterion of a completed Spike stated as a comparison: its options, its measures, its
    decision and the answer, the word given."""

    options: tuple[str, ...]
    measures: tuple[str, ...]
    decision: str
    answer: str


class ComparisonError(ValueError):
    """A comparison of too few options or measures, a part of several lines or an option twice."""


def _on_one_line(part: str, text: str) -> str:
    """The text of the part, which must say something in one line; raises EmptyPartError naming
    the part when it is blank and ComparisonError when it holds several lines."""
    said(part, text)
    if len(text.strip().splitlines()) > 1:
        raise ComparisonError(f"{part} takes one line")
    return text


def _each_once(options: Sequence[str]) -> tuple[str, ...]:
    """The options, each given once; raises ComparisonError naming the first repeated."""
    for number, option in enumerate(options, start=1):
        first = options.index(option) + 1
        if first != number:
            raise ComparisonError(f"option {number} repeats option {first}: {option!r}")
    return tuple(options)


def options_listed(options: Sequence[str]) -> str:
    """The options in double quotes, one after another, as a refusal names them."""
    return ", ".join(f'"{each}"' for each in options)


def make_comparison(options: Sequence[str], measures: Sequence[str]) -> Comparison:
    """The criterion of a Spike stated as the options given, compared on the measures given.

    Raises EmptyPartError naming `option N` or `measure N` when it is blank, and ComparisonError
    when a part holds several lines, an option is given twice, fewer than LEAST_OPTIONS options
    or fewer than LEAST_MEASURES measures are given.
    """
    stated = Comparison(
        _each_once([_on_one_line(f"option {n}", each) for n, each in enumerate(options, start=1)]),
        tuple(_on_one_line(f"measure {n}", each) for n, each in enumerate(measures, start=1)),
    )
    if len(stated.options) < LEAST_OPTIONS:
        raise ComparisonError(
            f"a comparison takes {LEAST_OPTIONS} options or more, not {len(stated.options)}"
        )
    if len(stated.measures) < LEAST_MEASURES:
        raise ComparisonError(
            f"a comparison takes {LEAST_MEASURES} measure or more, not {len(stated.measures)}"
        )
    return stated
