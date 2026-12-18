"""The writes of fgraph once the reader of stdout has closed: dropped, never raised."""

import pytest

from flowgraph.reader_gone import READER_GONE, Reader, ending_waits, kept_writing, status_after

pytestmark = pytest.mark.model


def refusing(text: str) -> None:
    raise BrokenPipeError


def test_a_write_the_pipe_refuses_is_dropped_and_marks_the_reader_gone() -> None:
    reader = Reader()
    kept_writing(reader, refusing)("a line\n")
    assert reader.gone


def test_a_write_after_the_reader_is_gone_is_not_tried() -> None:
    written: list[str] = []
    reader = Reader(gone=True)
    kept_writing(reader, written.append)("a line\n")
    assert written == []


def test_a_write_the_pipe_takes_is_written() -> None:
    written: list[str] = []
    kept_writing(Reader(), written.append)("a line\n")
    assert written == ["a line\n"]


def test_a_wait_after_the_reader_is_gone_ends_the_command() -> None:
    waited: list[float] = []
    with pytest.raises(BrokenPipeError):
        ending_waits(Reader(gone=True), waited.append)(60)
    assert waited == []


def test_a_wait_with_the_reader_there_waits() -> None:
    waited: list[float] = []
    ending_waits(Reader(), waited.append)(60)
    assert waited == [60]


@pytest.mark.parametrize(
    ("status", "gone", "ended"),
    [(0, True, READER_GONE), (0, False, 0), (2, True, 2), (2, False, 2)],
)
def test_a_run_that_ended_0_ends_141_once_the_reader_is_gone(
    status: int, gone: bool, ended: int
) -> None:
    assert status_after(status, Reader(gone=gone)) == ended
