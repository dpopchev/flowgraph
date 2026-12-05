"""The text of status with the notes of local/inbox: a block above the first bucket, if any."""

import pytest

from flowgraph.status import status_text
from flowgraph.status.buckets import COMPLETED_BUCKET

pytestmark = pytest.mark.view

NOTES = ["a.md", "b.md"]


def test_the_notes_open_the_text_under_their_heading_and_count() -> None:
    assert status_text([], inbox=NOTES).splitlines()[:3] == ["Inbox (2)", "  a.md", "  b.md"]


def test_with_no_note_the_first_line_is_the_heading_of_the_first_bucket() -> None:
    assert status_text([]).splitlines()[0].startswith("Backlog (")


def test_the_notes_stay_above_the_first_bucket_when_buckets_are_named() -> None:
    text = status_text([], buckets={COMPLETED_BUCKET}, inbox=NOTES)
    assert text.splitlines()[:3] == ["Inbox (2)", "  a.md", "  b.md"]
