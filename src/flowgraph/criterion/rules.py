"""The form Rules of a criterion: a Given, a When and the rules that take the place of the Then."""

from collections.abc import Sequence
from dataclasses import dataclass

from flowgraph.criterion.blank import said

# The least number of rules a Then stated in rules holds.
LEAST_RULES = 2


@dataclass(frozen=True)
class Rules:
    """The criterion of a Story whose Then is stated as rules, each one that holds after the When.

    Built only by make_rules: a Given and a When that say something, and LEAST_RULES rules or more,
    none blank.
    """

    given: str
    when: str
    rules: tuple[str, ...]


class RulesError(ValueError):
    """A Then stated in fewer rules than LEAST_RULES."""


def make_rules(given: str, when: str, rules: Sequence[str]) -> Rules:
    """The criterion of a Story whose Then is stated as the rules given, in order.

    Raises EmptyPartError naming the given, the when or `rule N` when it is blank, and RulesError
    when fewer than LEAST_RULES rules are given.
    """
    stated = Rules(
        said("given", given),
        said("when", when),
        tuple(said(f"rule {number}", rule) for number, rule in enumerate(rules, start=1)),
    )
    if len(stated.rules) < LEAST_RULES:
        raise RulesError(
            f"a Then stated in rules takes {LEAST_RULES} rules or more, not {len(stated.rules)}"
        )
    return stated
