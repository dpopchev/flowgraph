"""The states a move of the record can have sent since the one last written (B-0212)."""

from flowgraph.tracker.earlier import sent_since

STATES = {"backlog": "To Do", "in-progress": "Doing", "completed": "Done", "removed": "Removed"}


def test_to_do_kept_and_completed_accepts_doing() -> None:
    assert sent_since("To Do", "completed", STATES) == ("Doing",)


def test_to_do_kept_and_removed_accepts_doing() -> None:
    assert sent_since("To Do", "removed", STATES) == ("Doing",)


def test_done_kept_and_completed_accepts_none() -> None:
    assert sent_since("Done", "completed", STATES) == ()


def test_to_do_kept_and_in_progress_accepts_none() -> None:
    assert sent_since("To Do", "in-progress", STATES) == ()


def test_a_kept_state_mapped_by_two_buckets_counts_from_the_first() -> None:
    states = {"backlog": "Open", "in-progress": "Open", "completed": "Done"}
    assert sent_since("Open", "completed", states) == ("Open",)


def test_a_kept_state_mapped_by_the_last_two_buckets_accepts_none() -> None:
    states = {"backlog": "To Do", "in-progress": "Done", "completed": "Done"}
    assert sent_since("Done", "completed", states) == ()


def test_a_kept_state_that_maps_to_no_bucket_accepts_none() -> None:
    assert sent_since("Blocked", "completed", STATES) == ()


def test_a_bucket_with_no_mapped_state_adds_none() -> None:
    states = {"backlog": "To Do", "completed": "Done"}
    assert sent_since("To Do", "completed", states) == ()
