"""The shapes of the classes of a term across the domains, read against the classes of src/."""

import pytest

from flowgraph.about.domains_role import listing_of
from flowgraph.about.domains_shape import Match, Shapes, shapes_of

pytestmark = pytest.mark.view

PARCEL = "class Parcel:\n    address: str\n    total: int\n"


def region(**extra: str) -> dict[str, str]:
    """Billing and shipping, each with an Order of other fields, and a returns whose Parcel has the
    fields of the Order of shipping; a module of the others given is added by its path."""
    texts = {
        "src/shop/billing/order.py": "class Order:\n    total: int\n    paid: bool\n",
        "src/shop/shipping/order.py": "class Order:\n    address: str\n    total: int\n",
        "src/shop/returns/parcel.py": PARCEL,
    }
    return texts | {path.replace("__", "/") + ".py": text for path, text in extra.items()}


def shapes(term: str, texts: dict[str, str]) -> Shapes:
    """The shapes of the term in the domains listed from the texts."""
    return shapes_of(term, listing_of(term, texts).domains, texts)


def test_a_class_with_two_shapes_in_its_domains_lists_the_domains_of_each_shape() -> None:
    found = shapes("order", region())
    assert (found.name, found.groups) == (
        "Order",
        (("src/shop/billing",), ("src/shop/shipping",)),
    )


def test_the_shape_of_a_class_that_another_name_holds_in_another_domain_is_a_match() -> None:
    assert shapes("order", region()).matches == (
        Match("src/shop/shipping", "Order", "src/shop/returns", "Parcel"),
    )


def test_the_other_name_reads_the_match_the_other_way() -> None:
    assert shapes("parcel", region()).matches == (
        Match("src/shop/returns", "Parcel", "src/shop/shipping", "Order"),
    )


def test_the_order_of_the_fields_does_not_tell_two_shapes() -> None:
    texts = region(src__shop__stock__order="class Order:\n    total: int\n    address: str\n")
    assert shapes("order", texts).groups == (
        ("src/shop/billing",),
        ("src/shop/shipping", "src/shop/stock"),
    )


def test_domains_that_agree_on_a_shape_nobody_else_holds_print_nothing() -> None:
    texts = {
        "src/shop/billing/order.py": "class Order:\n    total: int\n    paid: bool\n",
        "src/shop/shipping/order.py": "class Order:\n    paid: bool\n    total: int\n",
    }
    assert shapes("order", texts) == Shapes("Order", (), ())


def test_a_class_with_no_field_never_shares_a_shape() -> None:
    texts = {
        "src/shop/billing/order.py": "class Order:\n    pass\n",
        "src/shop/returns/parcel.py": "class Parcel:\n    pass\n",
    }
    assert shapes("order", texts).matches == ()


def test_a_class_of_one_field_never_shares_a_shape() -> None:
    texts = {
        "src/shop/billing/order.py": "class Order:\n    total: int\n",
        "src/shop/returns/parcel.py": "class Parcel:\n    total: int\n",
    }
    assert shapes("order", texts).matches == ()


def test_a_class_of_the_same_domain_or_of_a_private_name_is_no_match() -> None:
    hidden = PARCEL.replace("Parcel", "_Parcel")
    texts = region(src__shop__billing__other=PARCEL, src__shop__stock__hidden=hidden)
    del texts["src/shop/returns/parcel.py"]
    assert shapes("order", texts).matches == (
        Match("src/shop/shipping", "Order", "src/shop/billing", "Parcel"),
    )


def test_a_file_that_is_not_valid_python_is_left_out_of_the_comparison() -> None:
    assert shapes("order", region(src__shop__stock__broken="class (:\n")).matches == (
        Match("src/shop/shipping", "Order", "src/shop/returns", "Parcel"),
    )
