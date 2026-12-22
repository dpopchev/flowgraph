"""The complexity of a work item: low, medium or high, kept for whoever hands it to an agent."""

from enum import StrEnum


class Complexity(StrEnum):
    """How hard a work item is, as its author judged it; the member is the word of its file."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# The complexities, in order.
COMPLEXITIES: tuple[Complexity, ...] = tuple(Complexity)


class ComplexityError(ValueError):
    """A word that is none of the complexities; the message names them."""


def make_complexity(word: str) -> Complexity:
    """The complexity the word names; raises ComplexityError naming the three when it is none."""
    try:
        return Complexity(word)
    except ValueError:
        raise ComplexityError(
            f"--complexity {word!r} is none of {', '.join(COMPLEXITIES)}"
        ) from None
