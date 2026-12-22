"""The homes of a term in the regions of the configuration, read from the texts of tracked files."""

import pytest

from flowgraph.about.domains import homes_of, name_of

pytestmark = pytest.mark.view

SOURCE = "class Search:\n    query: str\n    depth: int\n"
OTHER = "class Probe: ...\n"


@pytest.mark.parametrize(
    ("name", "named"),
    [
        ("10_search", "search"),
        ("43-search", "search"),
        ("01.search", "search"),
        ("2d_plot", "2d_plot"),
        ("10", "10"),
    ],
)
def test_a_number_prefix_is_dropped_to_match_a_term(name: str, named: str) -> None:
    assert name_of(name) == named


def test_a_folder_with_a_number_prefix_is_a_home_of_the_term_it_is_named_after() -> None:
    found = homes_of("search", {"lib/10_search/steps.py": SOURCE})
    assert [(each.path, [home.path for home in each.homes]) for each in found] == [
        ("lib/10_search", ["lib/10_search/"])
    ]


def test_a_region_folder_named_after_the_term_is_itself_the_home() -> None:
    found = homes_of(
        "validity", {"20_validity/check.py": OTHER, "20_validity/rules/rule.py": OTHER}
    )
    assert [(each.path, [home.path for home in each.homes]) for each in found] == [
        ("20_validity", ["20_validity/"])
    ]


def test_a_module_of_the_top_package_of_a_region_is_its_own_domain_by_the_path_of_its_file() -> (
    None
):
    texts = {"lib/mathlib/search.py": SOURCE, "lib/mathlib/more/probe.py": OTHER}
    assert [each.path for each in homes_of("search", texts)] == ["lib/mathlib/search.py"]


def test_two_regions_each_hold_their_own_top_package() -> None:
    texts = {
        "lib/mathlib/search.py": SOURCE,
        "lib/mathlib/probe.py": OTHER,
        "tools/kit/search.py": SOURCE,
        "tools/kit/other/probe.py": OTHER,
    }
    assert [each.path for each in homes_of("search", texts)] == [
        "lib/mathlib/search.py",
        "tools/kit/search.py",
    ]


def test_a_file_directly_in_a_region_is_its_own_domain() -> None:
    assert [each.path for each in homes_of("search", {"lib/search.py": SOURCE})] == [
        "lib/search.py"
    ]
