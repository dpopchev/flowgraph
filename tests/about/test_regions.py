"""The refusal of a region of fgraph about that is no folder of the repository root."""

import pytest

from flowgraph.about.regions import region_refusal

pytestmark = pytest.mark.view

FILES = ["handbook/10_order/a.tex", "lib/shop/order.py"]


@pytest.mark.parametrize("text", ["lib", "handbook, lib", " lib/ ,handbook/"])
def test_regions_that_each_hold_a_file_are_let_by(text: str) -> None:
    assert region_refusal(text, FILES) is None


@pytest.mark.parametrize("name", ["nowhere", "handbook/10_order", "..", "lib/shop"])
def test_a_region_that_is_no_folder_of_the_root_is_refused_naming_it(name: str) -> None:
    refusal = region_refusal(f"lib, {name}", FILES)
    assert refusal == (
        f'about.regions is "lib, {name}": {name} is no folder of the repository root'
    )
