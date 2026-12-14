"""The criterion of S-0305: fgraph about of a part-of term lists its types read from its whole.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

MODULE = "src/order.py"
SOURCE = "class Order:\n    pass\n\n\nclass OrderLine:\n    quantity: int\n"
TEXT = f"  model (1)\n    OrderLine  {MODULE}  (via order)\n      quantity: int\n"


def write(root: Path, path: str, text: str) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A record with order and order-line part-of order, and the module src/order.py."""
    fgraph(["add", "term", "order", "--means", "a request to buy"], tmp_path)
    fgraph(["add", "term", "order-line", "--means", "one item of an order"], tmp_path)
    fgraph(["relate", "order-line", "part-of", "order"], tmp_path)
    write(tmp_path, MODULE, SOURCE)
    return tmp_path


def model_of(out: str) -> list[dict[str, Any]]:
    """The key model of a JSON printed."""
    return json.loads(out)["model"]


def test_the_text_lists_the_type_of_a_part_read_from_its_whole(project: Path) -> None:
    about = fgraph(["about", "order-line"], project)
    assert (about.status, TEXT in about.out) == (0, True)


def test_the_json_lists_the_type_of_a_part_read_from_its_whole(project: Path) -> None:
    about = fgraph(["about", "order-line", "--format", "json"], project)
    entries = model_of(about.out)
    names = [kind["name"] for kind in entries[0]["types"]]
    assert (about.status, len(entries), entries[0]["path"], entries[0]["via"], names) == (
        0,
        1,
        MODULE,
        "order",
        ["OrderLine"],
    )


def test_a_part_with_a_module_of_its_own_lists_that_module_first_with_no_via(
    project: Path,
) -> None:
    write(project, "src/order_line.py", "class OrderLine:\n    price: int\n")
    entries = model_of(fgraph(["about", "order-line", "--format", "json"], project).out)
    assert [(each["path"], each["via"]) for each in entries] == [
        ("src/order_line.py", None),
        (MODULE, "order"),
    ]


def test_a_chain_of_two_levels_reads_the_module_of_the_farther_whole(project: Path) -> None:
    fgraph(["add", "term", "shop", "--means", "a place to buy"], project)
    fgraph(["relate", "order", "part-of", "shop"], project)
    write(project, "src/shop.py", "class OrderLine:\n    pass\n")
    entries = model_of(fgraph(["about", "order-line", "--format", "json"], project).out)
    assert [(each["path"], each["via"]) for each in entries] == [
        (MODULE, "order"),
        ("src/shop.py", "shop"),
    ]


def test_a_part_of_two_wholes_lists_a_hit_from_each(project: Path) -> None:
    fgraph(["add", "term", "basket", "--means", "what is carried"], project)
    fgraph(["relate", "order-line", "part-of", "basket"], project)
    write(project, "src/basket.py", "class OrderLine:\n    pass\n")
    entries = model_of(fgraph(["about", "order-line", "--format", "json"], project).out)
    assert sorted(each["via"] for each in entries) == ["basket", "order"]


def test_a_type_in_no_module_of_its_wholes_prints_no_model(project: Path) -> None:
    write(project, MODULE, "class Order:\n    pass\n")
    about = fgraph(["about", "order-line"], project)
    assert (about.status, "model" in about.out) == (0, False)
