"""The form Hazard of the criterion of a Risk: its trigger, its impact and its response."""

from dataclasses import dataclass
from enum import StrEnum

from flowgraph.criterion.blank import said
from flowgraph.criterion.part import CriterionPart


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
    planned = "" if response is None else said(CriterionPart.RESPONSE, response)
    return Hazard(said(CriterionPart.TRIGGER, trigger), said(CriterionPart.IMPACT, impact), planned)


class RiskAnswer(StrEnum):
    """How a Risk ends: its cause is gone, what handles it is on main, it is kept as it is, or it
    happened and a Bug or a Story was filed from it."""

    RESOLVED = "resolved"
    MITIGATED = "mitigated"
    ACCEPTED = "accepted"
    OCCURRED = "occurred"


# The answers a Risk takes, in the words a refusal lists them.
ANSWERS_LISTED = "resolved, mitigated, accepted or occurred"


@dataclass(frozen=True)
class AnsweredHazard:
    """The criterion of a completed Risk: its trigger, its impact, its response, its decision and
    the answer, one of the four words of RiskAnswer.

    Built only by make_answered_hazard: the decision says something.
    """

    trigger: str
    impact: str
    response: str
    decision: str
    answer: RiskAnswer


def make_answered_hazard(hazard: Hazard, decision: str, answer: RiskAnswer) -> AnsweredHazard:
    """The criterion of the Risk of that hazard once completed; raises EmptyPartError when the
    decision is blank."""
    held = said(CriterionPart.DECISION, decision)
    return AnsweredHazard(hazard.trigger, hazard.impact, hazard.response, held, answer)
