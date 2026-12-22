"""The homes of a term in the regions of the configuration, read from the texts of tracked files."""

import pytest

from flowgraph.about.domains import homes_of, name_of

pytestmark = pytest.mark.view

SOURCE = "class Order:\n    id: str\n    total: int\n"
OTHER = "class Other: ...\n"


@pytest.mark.parametrize(
    ("name", "named"),
    [
        ("10_order", "order"),
        ("43-order", "order"),
        ("01.order", "order"),
        ("2d_plot", "2d_plot"),
        ("10", "10"),
    ],
)
def test_a_number_prefix_is_dropped_to_match_a_term(name: str, named: str) -> None:
    assert name_of(name) == named


def test_a_folder_with_a_number_prefix_is_a_home_of_the_term_it_is_named_after() -> None:
    found = homes_of("order", {"lib/10_order/steps.py": SOURCE})
    assert [(each.path, [home.path for home in each.homes]) for each in found] == [
        ("lib/10_order", ["lib/10_order/"])
    ]


def test_a_region_folder_named_after_the_term_is_itself_the_home() -> None:
    found = homes_of("invoice", {"20_invoice/check.py": OTHER, "20_invoice/rules/rule.py": OTHER})
    assert [(each.path, [home.path for home in each.homes]) for each in found] == [
        ("20_invoice", ["20_invoice/"])
    ]


def test_a_module_of_the_top_package_of_a_region_is_its_own_domain_by_the_path_of_its_file() -> (
    None
):
    texts = {"lib/shop/order.py": SOURCE, "lib/shop/more/other.py": OTHER}
    assert [each.path for each in homes_of("order", texts)] == ["lib/shop/order.py"]


def test_two_regions_each_hold_their_own_top_package() -> None:
    texts = {
        "lib/shop/order.py": SOURCE,
        "lib/shop/other.py": OTHER,
        "tools/billing/order.py": SOURCE,
        "tools/billing/more/other.py": OTHER,
    }
    assert [each.path for each in homes_of("order", texts)] == [
        "lib/shop/order.py",
        "tools/billing/order.py",
    ]


def test_a_file_directly_in_a_region_is_its_own_domain() -> None:
    assert [each.path for each in homes_of("order", {"lib/order.py": SOURCE})] == ["lib/order.py"]
