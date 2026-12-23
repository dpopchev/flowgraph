"""The form Failing of the criterion of a Bug: the id of a test that fails."""

from dataclasses import dataclass

from flowgraph.criterion.blank import said
from flowgraph.criterion.part import CriterionPart

# The words between the path of a test and its name.
SEPARATOR = "::"


@dataclass(frozen=True)
class Failing:
    """The criterion of a Bug filed with the id of a failing test: observed, expected, the test
    and what it was seen on.

    Built only by make_failing: the test is PATH::NAME on one line.
    """

    observed: str
    expected: str
    test: str
    seen_on: str


class FailingTestError(ValueError):
    """The id of a test that is not PATH::NAME on one line."""


def _shaped(test: str) -> str:
    """The id of a test, which must be PATH::NAME on one line; raises FailingTestError."""
    path, _, name = test.partition(SEPARATOR)
    if len(test.splitlines()) > 1 or not name.strip() or not path or any(c.isspace() for c in path):
        raise FailingTestError(f"a test is PATH{SEPARATOR}NAME on one line, not {test!r}")
    return test


def make_failing(observed: str, expected: str, test: str, seen_on: str) -> Failing:
    """The criterion of a Bug filed with the id of a failing test.

    Raises EmptyPartError naming the first part that is blank, and FailingTestError when the test
    is not PATH::NAME on one line.
    """
    return Failing(
        said(CriterionPart.OBSERVED, observed),
        said(CriterionPart.EXPECTED, expected),
        _shaped(said(CriterionPart.TEST, test).strip()),
        said(CriterionPart.SEEN_ON, seen_on),
    )
