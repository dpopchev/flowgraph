"""The key done of the JSON of a work item: null before its completion, its six steps after."""

import json

import pytest

from flowgraph.across.feature_item import show_any_item
from flowgraph.output_format import OutputFormat
from flowgraph.status.done import Answer, DoneStep, Step
from tests.status.show_done_store import store

pytestmark = pytest.mark.view

STEPS = [
    DoneStep(Step.MERGED, Answer.YES, "3e9ae5c"),
    DoneStep(Step.TESTS, Answer.OFF),
    DoneStep(Step.RECORD, Answer.NO, "1 completed, 0 open, verified no"),
    DoneStep(Step.TAGGED, Answer.NO),
    DoneStep(Step.PUSHED, Answer.OFF),
    DoneStep(Step.INSTALLED, Answer.OFF),
]


def done(state: str) -> dict[str, dict[str, str | None]] | None:
    """The key done of the JSON of S-0001 in that state, given the steps STEPS."""
    return json.loads(show_any_item("S-0001", store(state), OutputFormat.JSON, lambda _: STEPS))[
        "done"
    ]


def test_done_is_null_for_an_item_of_the_backlog() -> None:
    assert done("backlog") is None


def test_a_completed_item_holds_the_six_steps() -> None:
    assert sorted(done("completed") or {}) == sorted(step.value for step in Step)


def test_a_step_that_is_off_has_the_answer_off_and_no_detail() -> None:
    assert (done("completed") or {})["tests"] == {"answer": "off", "detail": None}


def test_a_step_that_is_done_has_its_answer_and_its_detail() -> None:
    assert (done("completed") or {})["merged"] == {"answer": "yes", "detail": "3e9ae5c"}
