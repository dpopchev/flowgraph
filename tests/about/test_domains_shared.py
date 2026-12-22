"""The shapes two domains hold under different names, read from every class of the regions."""

import pytest

from flowgraph.about.domains_shared import Kept, classes_of, shared_of

pytestmark = pytest.mark.view

PAIR = "    id: int\n    total: int\n"


def region(**extra: str) -> dict[str, str]:
    """A Receipt of billing and a Slip of shipping with the fields id and total, a Note of desk
    with others; a module of the others given is added by its path, a double underscore a slash."""
    texts = {
        "src/shop/billing/receipt.py": f"class Receipt:\n{PAIR}",
        "src/shop/shipping/slip.py": "class Slip:\n    total: int\n    id: int\n",
        "src/shop/desk/note.py": "class Note:\n    text: str\n    author: str\n",
    }
    return texts | {path.replace("__", "/") + ".py": text for path, text in extra.items()}


def names(texts: dict[str, str], vocabulary: tuple[str, ...] = ()) -> list[list[str]]:
    """The class names of each shared shape, in the order of the listing."""
    return [[one.name for one in each.classes] for each in shared_of(vocabulary, texts)]


def test_a_shape_two_domains_hold_under_two_names_is_one_shape_with_both_classes() -> None:
    found = shared_of((), region())
    assert [(each.fields, each.domains) for each in found] == [(("id", "total"), 2)]
    assert found[0].classes == (
        Kept(
            "Receipt", "src/shop/billing", "src/shop/billing/receipt.py", frozenset({"id", "total"})
        ),
        Kept("Slip", "src/shop/shipping", "src/shop/shipping/slip.py", frozenset({"id", "total"})),
    )


def test_the_order_of_the_fields_is_no_part_of_the_shape() -> None:
    assert names(region()) == [["Receipt", "Slip"]]


def test_a_shape_one_domain_alone_holds_is_not_shared() -> None:
    assert names({"src/shop/desk/note.py": region()["src/shop/desk/note.py"]}) == []


def test_two_classes_of_one_domain_with_one_shape_are_not_shared() -> None:
    twins = {"src/shop/desk/twin.py": f"class Twin:\n{PAIR}\n\nclass Same:\n{PAIR}"}
    assert names(twins) == []


def test_one_name_in_two_domains_with_one_shape_is_not_shared() -> None:
    texts = {
        "src/shop/billing/slip.py": f"class Slip:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
    }
    assert names(texts) == []


def test_a_class_of_the_name_of_another_domain_is_listed_with_the_shape_it_shares() -> None:
    texts = region(src__shop__desk__slip=f"class Slip:\n{PAIR}")
    assert names(texts) == [["Receipt", "Slip", "Slip"]]


def test_a_class_of_one_field_or_of_none_has_no_shape() -> None:
    texts = {
        "src/shop/billing/a.py": "class One:\n    id: int\n\n\nclass Empty:\n    pass\n",
        "src/shop/shipping/b.py": "class Uno:\n    id: int\n\n\nclass Vacio:\n    pass\n",
    }
    assert (names(texts), classes_of(texts)) == ([], [])


def test_a_private_class_a_private_module_and_a_module_not_valid_python_are_left_out() -> None:
    texts = region(
        src__shop__desk___hidden=f"class Hidden:\n{PAIR}",
        src__shop__desk__shy=f"class _Shy:\n{PAIR}",
        src__shop__desk__broken="class Broken(:\n",
    )
    assert names(texts) == [["Receipt", "Slip"]]


def test_the_shapes_with_most_domains_come_first_then_by_their_field_names() -> None:
    texts = region(
        src__shop__desk__bill=f"class Bill:\n{PAIR}",
        src__shop__billing__pair="class Pair:\n    left: int\n    right: int\n",
        src__shop__shipping__couple="class Couple:\n    left: int\n    right: int\n",
    )
    assert names(texts) == [["Receipt", "Bill", "Slip"], ["Pair", "Couple"]]


def test_a_loose_module_of_the_top_package_is_its_own_domain_by_its_path() -> None:
    texts = {
        "src/shop/receipt.py": f"class Receipt:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
    }
    assert [(each.name, each.domain) for each in shared_of((), texts)[0].classes] == [
        ("Receipt", "src/shop/receipt.py"),
        ("Slip", "src/shop/shipping"),
    ]


def test_a_class_that_is_a_type_of_a_term_of_the_vocabulary_carries_the_term() -> None:
    texts = region(src__shop__billing__invoice=f"class Invoice:\n{PAIR}")
    found = shared_of(("invoice",), texts)
    assert [
        (one.name, terms) for one, terms in zip(found[0].classes, found[0].terms, strict=True)
    ] == [
        ("Invoice", ("invoice",)),
        ("Receipt", ()),
        ("Slip", ()),
    ]


def test_a_vocabulary_that_names_none_of_the_classes_leaves_every_class_with_no_term() -> None:
    assert shared_of(("order",), region())[0].terms == ((), ())
