"""The six steps of done of a completed work item, each yes, no or off from its facts."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from flowgraph.criterion import Reply

SHORT = 7


class Step(StrEnum):
    """A step of done, in the order fgraph lists them."""

    MERGED = "merged"
    TESTS = "tests"
    RECORD = "record"
    TAGGED = "tagged"
    PUSHED = "pushed"
    INSTALLED = "installed"


class Answer(StrEnum):
    """What a step says: done, not done, or not asked by the configuration."""

    YES = Reply.YES.value
    NO = Reply.NO.value
    OFF = "off"


@dataclass(frozen=True)
class DoneStep:
    """One step with its answer and, when there is one, the detail that backs it."""

    step: Step
    answer: Answer
    detail: str | None = None


@dataclass(frozen=True)
class DoneFacts:
    """What the record, git and the configuration say of a completed work item.

    A gate that is empty is unset. `tag` is the first v* tag that holds the commit, if any.
    """

    commit: str
    on_main: bool
    tasks_completed: int
    tasks_open: int
    verified: bool
    takes_answer: bool
    gate: str
    branch_mode: bool
    tag: str | None
    push_on: bool
    on_remote: bool
    install_on: bool
    install_noted: bool


def _yes_no(held: bool) -> Answer:
    return Answer.YES if held else Answer.NO


def _merged(facts: DoneFacts) -> DoneStep:
    return DoneStep(
        Step.MERGED, _yes_no(facts.on_main), facts.commit[:SHORT] if facts.on_main else None
    )


def _tests(facts: DoneFacts) -> DoneStep:
    if not facts.gate:
        return DoneStep(Step.TESTS, Answer.OFF)
    if facts.branch_mode:
        return DoneStep(Step.TESTS, Answer.YES, facts.gate)
    return DoneStep(Step.TESTS, Answer.NO, "trunk mode")


def _record(facts: DoneFacts) -> DoneStep:
    answer = (Reply.YES if facts.verified else Reply.NO) if facts.takes_answer else "none"
    detail = f"{facts.tasks_completed} completed, {facts.tasks_open} open, verified {answer}"
    held = (
        facts.tasks_open == 0
        and facts.tasks_completed > 0
        and (facts.verified or not facts.takes_answer)
    )
    return DoneStep(Step.RECORD, _yes_no(held), detail)


def _pushed(facts: DoneFacts) -> DoneStep:
    return DoneStep(Step.PUSHED, _yes_no(facts.on_remote) if facts.push_on else Answer.OFF)


def _installed(facts: DoneFacts) -> DoneStep:
    noted = _yes_no(facts.install_noted)
    return DoneStep(Step.INSTALLED, noted if facts.install_on else Answer.OFF)


def done_steps(facts: DoneFacts) -> list[DoneStep]:
    """The six steps of the facts, in their fixed order: merged, tests, record, tagged, ..."""
    tagged = DoneStep(Step.TAGGED, _yes_no(facts.tag is not None), facts.tag)
    return [
        _merged(facts),
        _tests(facts),
        _record(facts),
        tagged,
        _pushed(facts),
        _installed(facts),
    ]


def done_text(steps: Sequence[DoneStep]) -> str:
    """The block headed Done: one line per step, its name, its answer, then its detail if any."""
    width = max(len(each.step) for each in steps)

    def line(each: DoneStep) -> str:
        detail = "" if each.detail is None else f"  {each.detail}"
        return f"  {each.step:<{width}}  {each.answer}{detail}\n"

    return "Done\n" + "".join(line(each) for each in steps)
