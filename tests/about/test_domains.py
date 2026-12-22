"""The homes of a term in the domains of the source region, read from the texts of tracked files."""

import pytest

from flowgraph.about.domains import Domain, Home, homes_of
from flowgraph.about.model import ModelField, ModelType
from flowgraph.about.modelled import ModelFile

pytestmark = pytest.mark.view

ORDER = ModelType("Order", (), (ModelField("total", "int"),))
SOURCE = "class Order:\n    total: int\n"


def test_a_file_named_after_the_term_makes_its_package_a_domain() -> None:
    found = homes_of("order", {"src/billing/order.py": SOURCE})
    assert found == [
        Domain(
            "src/billing",
            (Home("src/billing/order.py", (ModelFile("src/billing/order.py", (ORDER,)),)),),
        )
    ]


def test_two_packages_with_a_home_each_are_two_domains_by_path() -> None:
    texts = {"src/shipping/order.py": SOURCE, "src/billing/order.py": SOURCE}
    assert [each.path for each in homes_of("order", texts)] == ["src/billing", "src/shipping"]


def test_a_folder_named_after_the_term_is_its_own_domain_and_a_home_with_a_slash() -> None:
    texts = {"src/shop/order/lines.py": SOURCE, "src/shop/order/order.py": "class Other: ...\n"}
    found = homes_of("order", texts)
    assert [(each.path, [home.path for home in each.homes]) for each in found] == [
        ("src/shop/order", ["src/shop/order/"])
    ]


def test_the_classes_of_a_folder_home_are_read_from_each_of_its_files() -> None:
    found = homes_of("order", {"src/shop/order/lines.py": SOURCE})
    assert found[0].homes[0].files == (ModelFile("src/shop/order/lines.py", (ORDER,)),)


def test_a_module_deeper_than_the_top_package_is_a_domain_at_its_own_depth() -> None:
    found = homes_of("order", {"src/shop/billing/invoices/order.py": SOURCE})
    assert [each.path for each in found] == ["src/shop/billing/invoices"]


def test_a_loose_module_of_the_top_package_makes_the_top_package_a_domain() -> None:
    assert [each.path for each in homes_of("order", {"src/shop/order.py": SOURCE})] == ["src/shop"]


def test_a_class_named_after_another_term_is_no_class_of_the_home() -> None:
    found = homes_of("order", {"src/billing/order.py": "class Invoice:\n    total: int\n"})
    assert found[0].homes[0].files == ()


def test_the_name_rule_reads_a_hyphen_and_a_trailing_s_as_the_shortfall_does() -> None:
    texts = {"src/billing/purchase_orders.py": "class PurchaseOrder:\n    total: int\n"}
    assert [each.path for each in homes_of("purchase-order", texts)] == ["src/billing"]


def test_a_name_starting_with_an_underscore_and_a_file_outside_src_are_no_home() -> None:
    texts = {"src/billing/_order.py": SOURCE, "tests/billing/order.py": SOURCE}
    assert homes_of("order", texts) == []


def test_a_file_that_is_not_valid_python_is_a_home_with_no_class() -> None:
    found = homes_of("order", {"src/billing/order.py": "class Order(:\n"})
    assert found[0].homes == (Home("src/billing/order.py", ()),)


def test_a_file_that_is_no_python_is_no_home() -> None:
    assert homes_of("order", {"src/billing/order.md": "# Order\n"}) == []
