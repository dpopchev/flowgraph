"""The read of the model of a term from the disk: the types of the modules named after it."""

from pathlib import Path

import pytest

from flowgraph.about.model import ModelField, ModelType
from flowgraph.about.modelled import ModelFile, read_model, read_part_model

pytestmark = pytest.mark.view

ORDER = ModelType("Order", (), (ModelField("total", "int"),))
SOURCE = "class Order:\n    total: int\n"


def write(root: Path, path: str, text: str = SOURCE) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def test_a_file_whose_stem_is_the_term_is_read(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/order.py")
    assert read_model("order", tmp_path) == ([ModelFile("src/shop/order.py", (ORDER,))], [])


def test_a_file_whose_stem_has_a_trailing_s_is_read(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/orders.py")
    assert read_model("order", tmp_path) == ([ModelFile("src/shop/orders.py", (ORDER,))], [])


def test_a_hyphen_of_the_term_is_read_as_an_underscore(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/purchase_order.py")
    found, _ = read_model("purchase-order", tmp_path)
    assert [made.path for made in found] == ["src/shop/purchase_order.py"]


def test_a_folder_named_after_the_term_is_read_whole_at_any_depth(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/order/lines.py")
    write(tmp_path, "src/shop/order/deep/more.py")
    found, _ = read_model("order", tmp_path)
    assert [made.path for made in found] == [
        "src/shop/order/deep/more.py",
        "src/shop/order/lines.py",
    ]


def test_a_name_starting_with_an_underscore_is_skipped(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/order/__init__.py")
    write(tmp_path, "src/shop/_order.py")
    assert read_model("order", tmp_path) == ([], [])


def test_a_file_named_after_another_term_is_not_read(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/widget.py")
    assert read_model("order", tmp_path) == ([], [])


def test_a_file_that_is_not_valid_python_is_left_out_and_listed(tmp_path: Path) -> None:
    write(tmp_path, "src/shop/order.py")
    write(tmp_path, "src/other/order.py", "class (:\n")
    assert read_model("order", tmp_path) == (
        [ModelFile("src/shop/order.py", (ORDER,))],
        ["src/other/order.py"],
    )


def test_a_root_with_no_src_gives_nothing(tmp_path: Path) -> None:
    assert read_model("order", tmp_path) == ([], [])


LINE = ModelType("OrderLine", (), ())
TWO = "class Order:\n    pass\n\n\nclass OrderLine:\n    pass\n"
PART_OF = {"order-line": ["order"], "order": ["shop"]}


def test_part_of_a_part_is_read_from_the_module_of_its_whole(tmp_path: Path) -> None:
    write(tmp_path, "src/order.py", TWO)
    assert read_part_model("order-line", tmp_path, PART_OF) == (
        [ModelFile("src/order.py", (LINE,), "order")],
        [],
    )


def test_part_of_a_chain_of_two_levels_is_read_nearest_first(tmp_path: Path) -> None:
    write(tmp_path, "src/shop.py", "class OrderLine:\n    pass\n")
    write(tmp_path, "src/order.py", TWO)
    found, _ = read_part_model("order-line", tmp_path, PART_OF)
    assert [(made.path, made.via) for made in found] == [
        ("src/order.py", "order"),
        ("src/shop.py", "shop"),
    ]


def test_part_of_two_wholes_lists_a_hit_from_each_with_its_via(tmp_path: Path) -> None:
    write(tmp_path, "src/order.py", TWO)
    write(tmp_path, "src/basket.py", TWO)
    found, _ = read_part_model("order-line", tmp_path, {"order-line": ["order", "basket"]})
    assert [(made.path, made.via) for made in found] == [
        ("src/order.py", "order"),
        ("src/basket.py", "basket"),
    ]


def test_part_of_a_whole_whose_module_holds_no_such_type_is_left_out(tmp_path: Path) -> None:
    write(tmp_path, "src/order.py", "class Order:\n    pass\n")
    assert read_part_model("order-line", tmp_path, PART_OF) == ([], [])


def test_part_of_a_whole_module_that_is_not_valid_python_is_among_the_unread(
    tmp_path: Path,
) -> None:
    write(tmp_path, "src/order.py", "class (:\n")
    assert read_part_model("order-line", tmp_path, PART_OF) == ([], ["src/order.py"])


def test_part_of_nothing_reads_nothing(tmp_path: Path) -> None:
    write(tmp_path, "src/order.py", TWO)
    assert read_part_model("order-line", tmp_path, {}) == ([], [])
