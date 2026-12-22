"""The listing of the shapes two domains hold under different names, as text and as JSON."""

import json

import pytest

from flowgraph.about.domains_shared import shared_of
from flowgraph.about.domains_shared_text import shared_json, shared_text

pytestmark = pytest.mark.view

PAIR = "    id: int\n    total: int\n"


def pairs(count: int) -> dict[str, str]:
    """A shape of two fields held by count classes, each of a domain of its own, and one more of
    other fields."""
    texts = {
        f"src/shop/d{place:02}/c{place:02}.py": f"class C{place:02}:\n{PAIR}"
        for place in range(count)
    }
    return texts | {"src/shop/desk/note.py": "class Note:\n    text: str\n    author: str\n"}


def shapes(texts: dict[str, str], vocabulary: tuple[str, ...] = ()) -> str:
    """The text of the listing of the shapes of the texts."""
    return shared_text(shared_of(vocabulary, texts), ("src",))


def test_the_shape_is_one_line_with_its_two_classes_each_under_its_domain_and_file() -> None:
    texts = {
        "src/shop/billing/receipt.py": f"class Receipt:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
        "src/shop/desk/note.py": "class Note:\n    text: str\n    author: str\n",
    }
    assert shapes(texts) == (
        "shapes under different names (1)\n"
        "  id, total  (2 domains)\n"
        "    Receipt  src/shop/billing  src/shop/billing/receipt.py\n"
        "    Slip  src/shop/shipping  src/shop/shipping/slip.py\n"
    )


def test_a_class_a_term_names_has_the_term_beside_it() -> None:
    texts = {
        "src/shop/billing/invoice.py": f"class Invoice:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
    }
    assert shapes(texts, ("invoice",)).splitlines()[2:] == [
        "    Invoice  src/shop/billing  src/shop/billing/invoice.py  type of invoice",
        "    Slip  src/shop/shipping  src/shop/shipping/slip.py",
    ]


def test_a_loose_module_is_named_once_as_its_domain_and_its_file() -> None:
    texts = {
        "src/shop/receipt.py": f"class Receipt:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
    }
    assert shapes(texts).splitlines()[2] == "    Receipt  src/shop/receipt.py"


def test_past_five_classes_the_rest_of_a_shape_is_one_line_with_their_count() -> None:
    lines = shapes(pairs(8)).splitlines()
    assert (len(lines), lines[-1]) == (8, "    3 more classes")


def test_past_ten_shapes_the_rest_is_one_line_with_their_count() -> None:
    texts = {}
    for number in range(12):
        fields = f"    a{number}: int\n    b{number}: int\n"
        texts[f"src/shop/left/c{number}.py"] = f"class Left{number}:\n{fields}"
        texts[f"src/shop/right/c{number}.py"] = f"class Right{number}:\n{fields}"
    lines = shapes(texts).splitlines()
    assert (lines[0], lines[-1], len(lines)) == (
        "shapes under different names (12)",
        "  2 more shapes",
        1 + 10 * 3 + 1,
    )


def test_no_shared_shape_is_one_line_naming_the_regions() -> None:
    assert shared_text([], ("src", "lib")) == (
        "no two domains of src/, lib/ hold a shape under different names\n"
    )


def test_the_json_holds_the_count_the_fold_and_each_shape_with_its_classes() -> None:
    texts = {
        "src/shop/billing/invoice.py": f"class Invoice:\n{PAIR}",
        "src/shop/shipping/slip.py": f"class Slip:\n{PAIR}",
    }
    document = json.loads(shared_json(shared_of(("invoice",), texts)))
    assert document == {
        "kind": "shapes",
        "count": 1,
        "folded": 0,
        "shapes": [
            {
                "fields": ["id", "total"],
                "domains": 2,
                "classes": [
                    {
                        "name": "Invoice",
                        "domain": "src/shop/billing",
                        "path": "src/shop/billing/invoice.py",
                        "terms": ["invoice"],
                    },
                    {
                        "name": "Slip",
                        "domain": "src/shop/shipping",
                        "path": "src/shop/shipping/slip.py",
                        "terms": [],
                    },
                ],
                "classes_folded": 0,
            }
        ],
    }


def test_the_json_of_no_shared_shape_is_a_count_of_zero_and_no_shape() -> None:
    assert json.loads(shared_json([])) == {"kind": "shapes", "count": 0, "folded": 0, "shapes": []}
