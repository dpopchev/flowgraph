"""The step of a counterpart in Azure DevOps: one read, then a write of only what differs."""

import json
from dataclasses import dataclass, field

import pytest

from flowgraph.record.config_file import TrackerName
from flowgraph.tracker.azure import Answer, AzureRequest
from flowgraph.tracker.azure_step import stepped_by
from flowgraph.tracker.port import (
    ExternalName,
    Step,
    TokenRefusedError,
    TrackerAccess,
    TrackerError,
)

ACCESS = TrackerAccess(TrackerName.AZURE_DEVOPS, "org", "Proj", "made-up-token")
URL = "https://dev.azure.com/org/Proj/_apis/wit/workitems/12?api-version=7.1"
NAME = ExternalName("AB#12")


def step(
    state: str = "Doing",
    blocked: bool = False,
    kind: str | None = "story",
    accepted: tuple[str, ...] = (),
    read_as: tuple[str, ...] = (),
) -> Step:
    """A step of the counterpart AB#12."""
    return Step(NAME, state, kind, "blocked", blocked, accepted, read_as)


def got(state: str, tags: str | None) -> Answer:
    """The answer of Azure DevOps to a read of a counterpart in that state with those tags."""
    fields = {"System.State": state, **({} if tags is None else {"System.Tags": tags})}
    return Answer(200, json.dumps({"id": 12, "fields": fields}).encode())


@dataclass
class FakeSend:
    """Azure DevOps that answers each request in turn, keeping each."""

    answers: list[Answer]
    sent: list[AzureRequest] = field(default_factory=list)

    def __call__(self, request: AzureRequest) -> Answer:
        """Keep the request and give the next answer."""
        self.sent.append(request)
        return self.answers.pop(0)


def run(answers: list[Answer], each: Step) -> FakeSend:
    """Step the counterpart through a fake send holding the answers."""
    send = FakeSend(answers)
    stepped_by(send, ACCESS)(each)
    return send


def test_a_counterpart_in_a_state_no_step_accepts_is_read_and_left_as_it_is() -> None:
    send = FakeSend([got("Removed", "story")])
    left = stepped_by(send, ACCESS)(step(accepted=("Doing", "To Do")))
    assert (left, [each.method for each in send.sent]) == ("Removed", ["GET"])


def test_a_counterpart_in_the_state_last_written_is_stepped() -> None:
    send = FakeSend([got("To Do", "story"), Answer(200, b"{}")])
    left = stepped_by(send, ACCESS)(step(accepted=("Doing", "To Do")))
    assert (left, [each.method for each in send.sent]) == (None, ["GET", "PATCH"])


def test_a_counterpart_in_step_is_read_and_never_written() -> None:
    sent = run([got("Doing", "story")], step()).sent
    assert [(each.method, each.url, each.body) for each in sent] == [("GET", URL, ())]


def test_a_counterpart_in_another_state_is_patched_in_its_state_alone() -> None:
    sent = run([got("To Do", "story"), Answer(200, b"{}")], step()).sent[1]
    assert [(op.path, op.value) for op in sent.body] == [("/fields/System.State", "Doing")]


def test_a_blocked_item_adds_the_blocked_tag_and_keeps_the_tag_of_a_person() -> None:
    sent = run([got("Doing", "story; mine"), Answer(200, b"{}")], step(blocked=True)).sent[1]
    assert [(op.op, op.path, op.value) for op in sent.body] == [
        ("replace", "/fields/System.Tags", "mine; story; blocked")
    ]


def test_an_unblocked_item_drops_the_blocked_tag_alone() -> None:
    sent = run([got("Doing", "blocked; mine; story"), Answer(200, b"{}")], step()).sent[1]
    assert [(op.op, op.path, op.value) for op in sent.body] == [
        ("replace", "/fields/System.Tags", "mine; story")
    ]


def test_an_unblock_of_blocked_story_replaces_the_tags_so_the_blocked_tag_goes() -> None:
    sent = run([got("Doing", "blocked; story"), Answer(200, b"{}")], step()).sent[1]
    assert [(op.op, op.path, op.value) for op in sent.body] == [
        ("replace", "/fields/System.Tags", "story")
    ]


def test_tags_in_another_order_are_in_step() -> None:
    assert len(run([got("Doing", "blocked;story")], step(blocked=True)).sent) == 1


def test_a_counterpart_with_no_tags_gets_the_kind_tag() -> None:
    sent = run([got("Doing", None), Answer(200, b"{}")], step()).sent[1]
    assert [(op.op, op.path, op.value) for op in sent.body] == [
        ("add", "/fields/System.Tags", "story")
    ]


def test_a_blocked_counterpart_with_no_tags_gets_its_tags_by_add() -> None:
    sent = run([got("Doing", None), Answer(200, b"{}")], step(blocked=True)).sent[1]
    assert [(op.op, op.path, op.value) for op in sent.body] == [
        ("add", "/fields/System.Tags", "story; blocked")
    ]


@pytest.mark.parametrize(
    "answer", [Answer(401, b""), Answer(203, b"<html>"), Answer(200, b"<html>")]
)
def test_a_refused_token_raises_token_refused(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError):
        run([answer], step())


def test_another_failure_never_names_the_token() -> None:
    with pytest.raises(TrackerError) as failure:
        run([Answer(500, b"made-up-token")], step())
    assert "made-up-token" not in str(failure.value)


def test_a_counterpart_in_a_state_the_bucket_lists_is_read_and_never_written() -> None:
    each = step(accepted=("Doing", "To Do"), read_as=("In Review",))
    send = FakeSend([got("In Review", "story")])
    left = stepped_by(send, ACCESS)(each)
    assert (left, [(each.method, each.body) for each in send.sent]) == (None, [("GET", ())])


def test_a_counterpart_in_a_state_the_bucket_lists_gets_its_tags_and_keeps_its_state() -> None:
    each = step(blocked=True, accepted=("Doing",), read_as=("In Review",))
    send = FakeSend([got("In Review", "story"), Answer(200, b"{}")])
    left = stepped_by(send, ACCESS)(each)
    assert (left, [(op.path, op.value) for op in send.sent[1].body]) == (
        None,
        [("/fields/System.Tags", "story; blocked")],
    )


def test_a_counterpart_in_a_state_the_bucket_lists_not_given_is_left_as_it_is() -> None:
    each = step(accepted=("Doing", "To Do"), read_as=("In Review",))
    send = FakeSend([got("Resolved", "story")])
    left = stepped_by(send, ACCESS)(each)
    assert (left, [each.method for each in send.sent]) == ("Resolved", ["GET"])


def test_a_counterpart_in_a_state_the_earlier_bucket_listed_is_stepped_on() -> None:
    each = step(state="Done", accepted=("Doing", "In Review"))
    sent = run([got("In Review", "story"), Answer(200, b"{}")], each).sent[1]
    assert [(op.path, op.value) for op in sent.body] == [("/fields/System.State", "Done")]
