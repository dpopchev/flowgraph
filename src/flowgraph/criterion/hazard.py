"""The form Hazard of the criterion of a Risk: its trigger, its impact and its response."""

from dataclasses import dataclass

from flowgraph.criterion.blank import said


@dataclass(frozen=True)
class Hazard:
    """The criterion of a Risk: what is observed when it happens, what it costs then, and what is
    planned for it while it is open, empty for none.

    Built only by make_hazard: the trigger and the impact say something.
    """

    trigger: str
    impact: str
    response: str = ""


def make_hazard(trigger: str, impact: str, response: str | None = None) -> Hazard:
    """The criterion of a Risk, with no response unless one is given.

    Raises EmptyPartError naming the first part that is blank, a response given among them.
    """
    planned = "" if response is None else said("response", response)
    return Hazard(said("trigger", trigger), said("impact", impact), planned)
