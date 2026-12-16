"""The text of the types a work item changed: under their term, none, or none changed (S-0329)."""

import pytest

from flowgraph.about.changed import Change, Changed, TypeChange
from flowgraph.about.links import ItemLinks
from flowgraph.about.text import item_text

pytestmark = pytest.mark.view


def text_of(types: Changed | None) -> str:
    """The text of a work item with no link, no term and no line, holding those types."""
    return item_text(ItemLinks("S-0002", "a title", {}, [], [], types))


def test_a_work_item_with_no_commit_prints_no_types_line() -> None:
    assert text_of(None) == "S-0002  a title\n"


def test_a_work_item_whose_commits_changed_no_type_says_so() -> None:
    assert text_of(Changed((), ())) == "S-0002  a title\n  types  none changed\n"


def test_a_changed_type_is_listed_under_its_term_with_its_detail_joined() -> None:
    changed = TypeChange(
        "order", "Order", "src/shop/order.py", Change.CHANGED, ("+ total: int", "- id: str")
    )
    assert text_of(Changed((changed,), ())) == (
        "S-0002  a title\n"
        "  types (1)\n"
        "    order\n"
        "      Order  src/shop/order.py  changed  + total: int, - id: str\n"
    )


def test_a_type_of_no_term_is_listed_apart_without_detail() -> None:
    added = TypeChange(None, "Parcel", "src/shop/shipping.py", Change.ADDED)
    assert text_of(Changed((added,), ())) == (
        "S-0002  a title\n  types (1)\n    no term\n      Parcel  src/shop/shipping.py  added\n"
    )


def test_the_types_of_one_term_share_its_line_and_the_count_is_of_the_types() -> None:
    first = TypeChange("order", "Line", "src/shop/order.py", Change.ADDED)
    second = TypeChange("order", "Total", "src/shop/order.py", Change.REMOVED)
    assert text_of(Changed((first, second), ())).splitlines()[1:] == [
        "  types (2)",
        "    order",
        "      Line  src/shop/order.py  added",
        "      Total  src/shop/order.py  removed",
    ]
