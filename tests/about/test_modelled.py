"""The read of the model of a term from the disk: the types of the modules named after it."""

from pathlib import Path

import pytest

from flowgraph.about.model import ModelField, ModelType
from flowgraph.about.modelled import ModelFile, read_model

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
