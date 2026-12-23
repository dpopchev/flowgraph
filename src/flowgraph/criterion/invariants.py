"""The form Invariants of a criterion: a Given, a When and the invariants that replace the Then."""

from collections.abc import Sequence
from dataclasses import dataclass

from flowgraph.criterion.blank import said
from flowgraph.criterion.part import CriterionPart

# The least number of invariants a Then stated in invariants holds.
LEAST_INVARIANTS = 2


@dataclass(frozen=True)
class Invariants:
    """The criterion of a Story whose Then is stated as invariants, each one holding after the When.

    Built only by make_invariants: a Given and a When that say something, and LEAST_INVARIANTS
    invariants or more, none blank.
    """

    given: str
    when: str
    invariants: tuple[str, ...]


class InvariantsError(ValueError):
    """A Then stated in fewer invariants than LEAST_INVARIANTS."""


def make_invariants(given: str, when: str, invariants: Sequence[str]) -> Invariants:
    """The criterion of a Story whose Then is stated as the invariants given, in order.

    Raises EmptyPartError naming the given, the when or `invariant N` when it is blank, and
    InvariantsError when fewer than LEAST_INVARIANTS invariants are given.
    """
    stated = Invariants(
        said(CriterionPart.GIVEN, given),
        said(CriterionPart.WHEN, when),
        tuple(
            said(f"invariant {number}", invariant)
            for number, invariant in enumerate(invariants, start=1)
        ),
    )
    if len(stated.invariants) < LEAST_INVARIANTS:
        raise InvariantsError(
            f"a Then stated in invariants takes {LEAST_INVARIANTS} invariants or more, "
            f"not {len(stated.invariants)}"
        )
    return stated
