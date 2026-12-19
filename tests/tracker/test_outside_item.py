"""The outside items of the tracker: a counterpart under the area in progress that no item of the
record names and no new item's tag lists, and their text, one line each."""

from dataclasses import replace

import pytest

from flowgraph.record.tracker import Tracker
from flowgraph.tracker.drift import DriftRow
from flowgraph.tracker.outside_item import OutsideItem, outside_items_of, outside_text
from flowgraph.tracker.port import ExternalName, Seen
from tests.tracker.moved import WHEN

pytestmark = pytest.mark.view

TRACKER = Tracker(
    name=None,
    types={"story": "Issue"},
    states={"backlog": "To Do", "in-progress": "Doing", "completed": "Done", "removed": "Removed"},
    tags={"story": "story"},
    tag_blocked="blocked",
    area="Proj",
    iteration=None,
)
ALSO = replace(TRACKER, states_also={"in-progress": ("Resolved", "In Review")})
NAMED = DriftRow("S-0001", "AB#2", "first", "", "in-progress")


def counterpart(name: str = "AB#7", state: str = "Doing", tags: str = "") -> Seen:
    """A counterpart of a type the mapping does not hold, last changed by Ada."""
    return Seen(
        ExternalName(name), "Impediment", "Outside work", "", state, tags, "Proj", "Ada", WHEN
    )


def test_an_in_progress_counterpart_no_item_names_is_an_outside_item() -> None:
    found = outside_items_of([counterpart()], [NAMED], TRACKER)
    assert found == (OutsideItem("AB#7", "Impediment", "Doing", "Outside work", "Ada"),)


def test_a_counterpart_an_item_names_is_not_an_outside_item() -> None:
    assert outside_items_of([counterpart("AB#2")], [NAMED], TRACKER) == ()


def test_a_counterpart_not_in_progress_is_not_an_outside_item() -> None:
    assert outside_items_of([counterpart(state="To Do")], [NAMED], TRACKER) == ()


def test_a_counterpart_in_the_removed_state_is_not_an_outside_item() -> None:
    assert outside_items_of([counterpart(state="Removed")], [NAMED], TRACKER) == ()


@pytest.mark.parametrize("state", ["Doing", "Resolved", "In Review"])
def test_a_counterpart_in_a_state_the_list_reads_as_in_progress_is_an_outside_item(
    state: str,
) -> None:
    found = outside_items_of([counterpart(state=state)], [NAMED], ALSO)
    assert [each.state for each in found] == [state]


def test_a_counterpart_in_a_state_the_list_does_not_name_is_not_an_outside_item() -> None:
    assert outside_items_of([counterpart(state="New")], [NAMED], ALSO) == ()


def test_a_state_of_the_list_is_compared_with_its_case() -> None:
    assert outside_items_of([counterpart(state="in review")], [NAMED], ALSO) == ()


def test_a_state_of_the_list_is_no_outside_item_without_the_list() -> None:
    assert outside_items_of([counterpart(state="Resolved")], [NAMED], TRACKER) == ()


def test_the_list_alone_lists_its_states_with_the_key_of_in_progress_unset() -> None:
    alone = replace(ALSO, states={"completed": "Done"})
    found = outside_items_of([counterpart(state="Resolved"), counterpart("AB#8")], [NAMED], alone)
    assert [each.name for each in found] == ["AB#7"]


def test_the_line_of_an_item_in_a_listed_state_keeps_the_state_it_holds() -> None:
    found = outside_items_of([counterpart(state="In Review")], [NAMED], ALSO)
    assert outside_text(found) == "AB#7\toutside\tImpediment\tIn Review\tOutside work\n"


def test_a_tagged_counterpart_is_left_to_its_add_line() -> None:
    assert outside_items_of([counterpart(tags="fgraph; story")], [NAMED], TRACKER) == ()


def test_each_outside_item_is_one_line_of_its_name_outside_type_state_and_title() -> None:
    found = outside_items_of([counterpart()], [NAMED], TRACKER)
    assert outside_text(found) == "AB#7\toutside\tImpediment\tDoing\tOutside work\n"


def test_who_changed_the_item_last_is_not_in_its_line_of_the_pull() -> None:
    found = (OutsideItem("AB#7", "Impediment", "Doing", "Outside work", "Ada"),)
    assert outside_text(found) == "AB#7\toutside\tImpediment\tDoing\tOutside work\n"


def test_no_outside_item_is_no_text() -> None:
    assert outside_text(()) == ""
