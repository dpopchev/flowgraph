"""The states a move of the record can have sent since the one last written (B-0212)."""

from flowgraph.tracker.earlier import accepted_states, sent_since

STATES = {"backlog": "To Do", "in-progress": "Doing", "completed": "Done", "removed": "Removed"}
LISTS = {"in-progress": ("In Review",), "completed": ("Closed",), "removed": ("Cut",)}


def test_the_list_of_the_bucket_of_the_state_written_is_accepted_beside_it() -> None:
    assert accepted_states("Doing", "completed", STATES, LISTS) == ("Doing", "In Review")


def test_the_lists_of_the_buckets_sent_since_are_accepted_too() -> None:
    held = accepted_states("To Do", "completed", STATES, LISTS)
    assert held == ("To Do", "Doing", "In Review")


def test_the_list_of_the_bucket_now_is_never_accepted() -> None:
    assert accepted_states("Doing", "in-progress", STATES, LISTS) == ("Doing",)


def test_with_no_list_the_accepted_states_are_the_written_and_those_sent_since() -> None:
    held = accepted_states("To Do", "completed", STATES, {})
    assert held == ("To Do", *sent_since("To Do", "completed", STATES))


def test_two_state_keys_on_one_state_accept_it_once_and_the_list_of_the_bucket_left() -> None:
    states = {"completed": "Done", "removed": "Done"}
    assert accepted_states("Done", "removed", states, LISTS) == ("Done", "Closed")


def test_two_state_keys_on_one_state_with_no_list_keep_the_accepted_of_a_release_before() -> None:
    states = {"completed": "Done", "removed": "Done"}
    assert accepted_states("Done", "removed", states, {}) == ("Done",)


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
