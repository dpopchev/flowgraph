"""Outside items in progress for the tests of S-0363: counterparts no item of the record names."""

from flowgraph.tracker.port import ExternalName, Seen
from tests.tracker.moved import WHEN


def outside(number: int) -> Seen:
    """The outside item AB#<number> in progress, of a type the mapping does not hold, last
    changed by Ada."""
    return Seen(
        ExternalName(f"AB#{number}"),
        "Impediment",
        f"Outside work {number}",
        "",
        "Doing",
        "",
        "Proj",
        "Ada",
        WHEN,
    )


def outside_seven() -> tuple[Seen, ...]:
    """Seven outside items in progress, AB#10 to AB#16."""
    return tuple(outside(number) for number in range(10, 17))
