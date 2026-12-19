"""Each bucket has a list of further states read as it beside the state its key writes: the keys
tracker.state-BUCKET-also, a state named under two of the keys refused, a seen state read as
every bucket it is mapped to."""

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.tracker import bucket_of, reads_as

pytestmark = pytest.mark.edge

BUCKETS = ("backlog", "in-progress", "completed", "removed")


@pytest.mark.parametrize("bucket", BUCKETS)
def test_the_list_of_each_bucket_is_read_as_its_names_stripped(bucket: str) -> None:
    held = make_config(f'[tracker]\nstate-{bucket}-also = " A ,B"\n').tracker.states_also
    assert held[bucket] == ("A", "B")


@pytest.mark.parametrize("bucket", BUCKETS)
def test_a_list_left_out_lists_no_state(bucket: str) -> None:
    assert make_config("").tracker.states_also[bucket] == ()


@pytest.mark.parametrize("bucket", BUCKETS)
@pytest.mark.parametrize("written", ["", "A,", "A, , B"])
def test_a_blank_name_in_any_list_is_refused_saying_what_the_key_takes(
    bucket: str, written: str
) -> None:
    with pytest.raises(ConfigError) as refused:
        make_config(f'[tracker]\nstate-{bucket}-also = "{written}"\n')
    assert str(refused.value) == (
        f'tracker.state-{bucket}-also is "{written}": it takes state names separated by commas'
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            '[tracker]\nstate-backlog = "New"\nstate-backlog-also = "New"\n',
            "tracker.state-backlog-also names New, which tracker.state-backlog names too:"
            " a state is one bucket",
        ),
        (
            '[tracker]\nstate-completed-also = "Closed"\nstate-removed = "Closed"\n',
            "tracker.state-removed names Closed, which tracker.state-completed-also names too:"
            " a state is one bucket",
        ),
        (
            '[tracker]\nstate-completed-also = "Closed"\nstate-removed-also = "Closed"\n',
            "tracker.state-removed-also names Closed, which tracker.state-completed-also names"
            " too: a state is one bucket",
        ),
        (
            '[tracker]\nstate-backlog-also = "A, B"\nstate-in-progress-also = "B"\n',
            "tracker.state-in-progress-also names B, which tracker.state-backlog-also names"
            " too: a state is one bucket",
        ),
    ],
)
def test_a_state_named_under_two_keys_with_a_list_among_them_is_refused_naming_both(
    text: str, message: str
) -> None:
    with pytest.raises(ConfigError) as refused:
        make_config(text)
    assert str(refused.value) == message


def test_two_state_keys_that_name_one_state_are_still_accepted() -> None:
    held = make_config('[tracker]\nstate-completed = "Done"\nstate-removed = "Done"\n')
    assert held.tracker.states == {"completed": "Done", "removed": "Done"}


TABLE = (
    '[tracker]\nstate-in-progress = "Active"\nstate-in-progress-also = "In Review"\n'
    'state-removed = "Gone"\nstate-removed-also = "Cut, Closed"\n'
)


@pytest.mark.parametrize(
    ("state", "bucket"),
    [
        ("Active", "in-progress"),
        ("In Review", "in-progress"),
        ("Cut", "removed"),
        ("Gone", "removed"),
    ],
)
def test_a_state_of_a_key_or_of_its_list_is_read_as_the_bucket(state: str, bucket: str) -> None:
    held = make_config(TABLE).tracker
    assert (reads_as(held, state, bucket), bucket_of(held, state)) == (True, bucket)


@pytest.mark.parametrize("state", ["in review", "Resolved", "Cut "])
def test_a_state_no_key_maps_is_read_as_no_bucket_and_the_case_is_kept(state: str) -> None:
    held = make_config(TABLE).tracker
    assert [reads_as(held, state, bucket) for bucket in BUCKETS] == [False] * 4


def test_a_state_two_keys_name_is_read_as_each_of_their_buckets_and_bucket_of_gives_the_first() -> (
    None
):
    held = make_config('[tracker]\nstate-completed = "Done"\nstate-removed = "Done"\n').tracker
    assert (
        reads_as(held, "Done", "completed"),
        reads_as(held, "Done", "removed"),
        bucket_of(held, "Done"),
    ) == (True, True, "completed")
