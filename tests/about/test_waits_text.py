"""What a work item waits for, worded as text and as JSON."""

import json

import pytest

from flowgraph.about.waits import Waiting, Waits, waits_json, waits_text

pytestmark = pytest.mark.view

TWO = Waits(
    "S-0003",
    "story",
    "the third title",
    (
        Waiting("S-0002", "backlog", "the second title", "S-0003"),
        Waiting("S-0001", "in-progress", "the first title", "S-0002"),
    ),
)
NONE = Waits("S-0001", "story", "the first title", ())


def test_two_waited_items_print_the_head_the_heading_with_its_count_and_the_two_lines() -> None:
    assert waits_text(TWO) == (
        "S-0003  the third title\n"
        "  waits for (2)\n"
        "    S-0002  backlog  the second title  (via S-0003)\n"
        "    S-0001  in-progress  the first title  (via S-0002)\n"
    )


def test_none_waited_prints_waits_for_nothing() -> None:
    assert waits_text(NONE) == "S-0001  the first title\n  waits for nothing\n"


def test_the_json_loads_to_the_four_keys() -> None:
    assert sorted(json.loads(waits_json(TWO))) == ["id", "kind", "title", "waits_for"]


def test_a_waited_item_in_the_json_loads_to_bucket_id_title_and_via() -> None:
    first = json.loads(waits_json(TWO))["waits_for"][0]
    assert first == {
        "bucket": "backlog",
        "id": "S-0002",
        "title": "the second title",
        "via": "S-0003",
    }


def test_two_calls_give_the_same_bytes() -> None:
    assert waits_json(TWO) == waits_json(TWO)
