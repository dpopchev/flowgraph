"""The step of a counterpart in Azure DevOps tells one the tracker does not hold, a 404 to the
read, from every other failure, which raises as before."""

import pytest

from flowgraph.tracker.azure import Answer
from flowgraph.tracker.azure_step import stepped_by
from flowgraph.tracker.port import GoneError, TokenRefusedError, TrackerError
from tests.tracker.test_azure_step import ACCESS, URL, FakeSend, got, run, step

NOT_FOUND = Answer(404, b'{"message": "TF401232: Work item 12 does not exist"}')


def test_a_404_to_the_read_raises_gone_and_sends_nothing_more() -> None:
    send = FakeSend([NOT_FOUND])
    with pytest.raises(GoneError):
        stepped_by(send, ACCESS)(step())
    assert [each.method for each in send.sent] == ["GET"]


def test_a_404_to_the_read_gives_the_message_of_any_failure() -> None:
    with pytest.raises(GoneError) as failure:
        run([NOT_FOUND], step())
    assert str(failure.value) == f"GET {URL} returned 404"


@pytest.mark.parametrize("status", [400, 403, 409, 429, 500, 503])
def test_another_status_to_the_read_is_no_gone(status: int) -> None:
    with pytest.raises(TrackerError) as failure:
        run([Answer(status, b"")], step())
    assert not isinstance(failure.value, GoneError)


@pytest.mark.parametrize("answer", [Answer(401, b""), Answer(203, b"<html>")])
def test_a_refused_token_is_no_gone(answer: Answer) -> None:
    with pytest.raises(TokenRefusedError):
        run([answer], step())


def test_a_404_to_the_write_is_no_gone() -> None:
    with pytest.raises(TrackerError) as failure:
        run([got("To Do", None), Answer(404, b"")], step())
    assert not isinstance(failure.value, GoneError)


def test_a_counterpart_held_is_read_then_written_as_before() -> None:
    sent = run([got("To Do", "story"), got("Doing", "story")], step()).sent
    assert [each.method for each in sent] == ["GET", "PATCH"]
