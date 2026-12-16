"""The types two texts of a source file differ by, under their term or under none (S-0329)."""

import pytest

from flowgraph.about.changed import Change, Changed, TypeChange, changed_types

pytestmark = pytest.mark.view

ORDER = "src/shop/order.py"
BEFORE = "class Order:\n    id: str\n"
TERMS = ["order", "shipment"]


def test_a_field_added_lists_the_type_as_changed_with_the_field() -> None:
    sources = {ORDER: (BEFORE, BEFORE + "    total: int\n")}
    assert changed_types(sources, TERMS, {}).types == (
        TypeChange("order", "Order", ORDER, Change.CHANGED, ("+ total: int",)),
    )


def test_a_field_removed_and_a_base_added_are_in_the_detail() -> None:
    sources = {ORDER: (BEFORE, "class Order(Entity):\n    pass\n")}
    assert changed_types(sources, TERMS, {}).types[0].detail == ("+ base Entity", "- id: str")


def test_a_field_whose_annotation_changed_is_removed_and_added() -> None:
    sources = {ORDER: (BEFORE, "class Order:\n    id: int\n")}
    assert changed_types(sources, TERMS, {}).types[0].detail == ("- id: str", "+ id: int")


def test_a_type_added_is_listed_as_added_with_no_detail() -> None:
    sources = {ORDER: (BEFORE, BEFORE + "\n\nclass Line:\n    qty: int\n")}
    assert changed_types(sources, TERMS, {}).types == (
        TypeChange("order", "Line", ORDER, Change.ADDED),
    )


def test_a_type_removed_is_listed_as_removed() -> None:
    sources = {ORDER: (BEFORE + "\n\nclass Line:\n    qty: int\n", BEFORE)}
    assert changed_types(sources, TERMS, {}).types == (
        TypeChange("order", "Line", ORDER, Change.REMOVED),
    )


def test_an_enum_member_added_is_in_the_detail() -> None:
    before = "from enum import Enum\n\n\nclass Kind(Enum):\n    HIGH = 'high'\n"
    sources = {ORDER: (before, before + "    LOW = 'low'\n")}
    assert changed_types(sources, TERMS, {}).types[0].detail == ("+ member LOW = 'low'",)


def test_a_type_of_a_module_no_term_is_named_after_is_listed_under_no_term() -> None:
    sources = {"src/shop/parcel.py": (None, "class Parcel:\n    weight: int\n")}
    assert changed_types(sources, TERMS, {}).types == (
        TypeChange(None, "Parcel", "src/shop/parcel.py", Change.ADDED),
    )


def test_a_type_named_like_a_part_of_term_is_listed_under_it_in_the_module_of_its_whole() -> None:
    sources = {ORDER: (None, "class Line:\n    qty: int\n\n\nclass Total:\n    sum: int\n")}
    assert changed_types(sources, ["order", "line"], {"line": ["order"]}).types == (
        TypeChange("line", "Line", ORDER, Change.ADDED),
        TypeChange("order", "Line", ORDER, Change.ADDED),
        TypeChange("order", "Total", ORDER, Change.ADDED),
    )


def test_a_folder_named_after_a_term_covers_the_types_of_the_files_below_it() -> None:
    sources = {"src/shop/order/lines.py": (None, "class Line:\n    qty: int\n")}
    assert [each.term for each in changed_types(sources, TERMS, {}).types] == ["order"]


def test_the_terms_come_first_by_name_then_the_types_of_no_term() -> None:
    sources = {
        "src/shop/parcel.py": (None, "class Parcel:\n    weight: int\n"),
        "src/shop/shipment.py": (None, "class Shipment:\n    id: str\n"),
        ORDER: (None, BEFORE),
    }
    assert [each.term for each in changed_types(sources, TERMS, {}).types] == [
        "order",
        "shipment",
        None,
    ]


def test_a_text_that_is_not_python_leaves_its_path_out_and_names_it() -> None:
    sources = {"src/shop/broken.py": (None, "class (\n"), ORDER: (None, BEFORE)}
    assert changed_types(sources, TERMS, {}) == Changed(
        (TypeChange("order", "Order", ORDER, Change.ADDED),), ("src/shop/broken.py",)
    )


def test_a_file_deleted_lists_each_of_its_types_as_removed() -> None:
    sources = {ORDER: (BEFORE, None)}
    assert changed_types(sources, TERMS, {}).types == (
        TypeChange("order", "Order", ORDER, Change.REMOVED),
    )


def test_a_text_with_the_same_types_changes_none() -> None:
    sources = {ORDER: (BEFORE, BEFORE + "\n\ndef total() -> int:\n    return 1\n")}
    assert changed_types(sources, TERMS, {}) == Changed((), ())
