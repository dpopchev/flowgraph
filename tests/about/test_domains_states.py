"""The names of the types of the family of every term of a world: what a state is for a walk."""

import pytest

from flowgraph.about.domains_world import states_of, world_of

pytestmark = pytest.mark.view

TEXTS = {
    "src/parcel/parcel.py": "class Base: ...\nclass Parcel(Base): ...\nclass SentParcel(Base): ...",
    "src/order/order.py": "class Order: ...\nclass OrderId: ...\n",
}


def test_the_states_are_the_classes_of_the_family_of_every_term() -> None:
    found = states_of(world_of(["parcel", "order"], TEXTS))
    assert found == {"Parcel", "SentParcel", "Order"}


def test_a_class_that_only_holds_the_word_of_a_term_is_no_state() -> None:
    assert "OrderId" not in states_of(world_of(["parcel", "order"], TEXTS))


def test_a_term_with_no_class_adds_no_state() -> None:
    assert states_of(world_of(["invoice"], TEXTS)) == frozenset()
