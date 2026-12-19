"""tracker.state-in-progress-also lists further states read as in progress; a state named under
two keys is refused naming both, and the mapping reads a seen state as its bucket, case kept."""

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.tracker import bucket_of

pytestmark = pytest.mark.edge

ACTIVE = '[tracker]\nstate-in-progress = "Active"\nstate-in-progress-also = "Resolved, In Review"\n'


def test_the_list_is_read_as_its_names_stripped_in_the_order_written() -> None:
    held = make_config(ACTIVE).tracker.states_also["in-progress"]
    assert held == ("Resolved", "In Review")


def test_blanks_around_the_commas_are_dropped() -> None:
    held = make_config('[tracker]\nstate-in-progress-also = "  A ,B  ,   C"\n').tracker.states_also[
        "in-progress"
    ]
    assert held == ("A", "B", "C")


def test_a_key_left_out_lists_no_state() -> None:
    held = make_config('[tracker]\nstate-in-progress = "Active"\n').tracker.states_also
    assert held == {"backlog": (), "in-progress": (), "completed": (), "removed": ()}


@pytest.mark.parametrize("written", ["", " ", "A,", ",A", "A, , B"])
def test_a_blank_name_is_refused_saying_what_the_key_takes(written: str) -> None:
    with pytest.raises(ConfigError) as refused:
        make_config(f'[tracker]\nstate-in-progress-also = "{written}"\n')
    assert str(refused.value) == (
        f'tracker.state-in-progress-also is "{written}": it takes state names separated by commas'
    )


ALSO_KEY = "tracker.state-in-progress-also"


@pytest.mark.parametrize(
    ("other", "state", "first", "second"),
    [
        ("state-backlog", "In Review", "tracker.state-backlog", ALSO_KEY),
        ("state-in-progress", "In Review", "tracker.state-in-progress", ALSO_KEY),
        ("state-completed", "Resolved", ALSO_KEY, "tracker.state-completed"),
        ("state-removed", "Resolved", ALSO_KEY, "tracker.state-removed"),
    ],
)
def test_a_state_of_another_key_and_of_the_list_is_refused_naming_both_keys(
    other: str, state: str, first: str, second: str
) -> None:
    text = f'[tracker]\nstate-in-progress-also = "Resolved, In Review"\n{other} = "{state}"\n'
    with pytest.raises(ConfigError) as refused:
        make_config(text)
    assert str(refused.value) == (
        f"{second} names {state}, which {first} names too: a state is one bucket"
    )


def test_two_state_keys_that_name_one_state_are_taken() -> None:
    held = make_config('[tracker]\nstate-completed = "Done"\nstate-removed = "Done"\n').tracker
    assert held.states == {"completed": "Done", "removed": "Done"}


def test_a_state_two_state_keys_name_is_read_as_the_first_bucket_in_the_flow_order() -> None:
    held = make_config('[tracker]\nstate-completed = "Done"\nstate-removed = "Done"\n').tracker
    assert bucket_of(held, "Done") == "completed"


def test_a_state_of_the_list_that_two_state_keys_name_is_refused_naming_the_list_and_one_key() -> (
    None
):
    text = '[tracker]\nstate-completed = "Done"\nstate-removed = "Done"\n'
    with pytest.raises(ConfigError) as refused:
        make_config(text + 'state-in-progress-also = "Done"\n')
    assert str(refused.value) == (
        f"tracker.state-completed names Done, which {ALSO_KEY} names too: a state is one bucket"
    )


def test_a_state_repeated_in_the_list_is_no_clash() -> None:
    held = make_config('[tracker]\nstate-in-progress-also = "Resolved, Resolved"\n')
    assert held.tracker.states_also["in-progress"] == ("Resolved", "Resolved")


@pytest.mark.parametrize(
    ("seen", "bucket"),
    [
        ("Active", "in-progress"),
        ("Resolved", "in-progress"),
        ("In Review", "in-progress"),
        ("Closed", "completed"),
        ("To Do", "backlog"),
        ("New", None),
        ("active", None),
    ],
)
def test_a_seen_state_is_read_as_its_bucket_compared_exactly(seen: str, bucket: str | None) -> None:
    held = make_config(ACTIVE + 'state-completed = "Closed"\nstate-backlog = "To Do"\n').tracker
    assert bucket_of(held, seen) == bucket


def test_a_list_with_the_key_of_its_bucket_unset_still_reads_its_states() -> None:
    held = make_config('[tracker]\nstate-in-progress-also = "Resolved"\n').tracker
    assert bucket_of(held, "Resolved") == "in-progress"
