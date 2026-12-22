"""The listing of the homes of a term with a name read as a role of a package left out (S-0392)."""

import pytest

from flowgraph.about.domains_role import Role, listing_of

pytestmark = pytest.mark.view

PACKAGES = ("billing", "shipping", "stock", "tax", "users")


def region(
    holding: tuple[str, ...], name: str = "types", source: str = "class Other: ...\n"
) -> dict[str, str]:
    """Five packages under the top package shop, the ones given holding a module of the name."""
    texts = {f"src/shop/{each}/main.py": "x = 1\n" for each in PACKAGES}
    texts |= {f"src/shop/{each}/{name}.py": source for each in holding}
    return texts


def test_a_name_most_packages_hold_as_a_file_with_no_class_named_after_it_is_a_role() -> None:
    found = listing_of("type", region(PACKAGES[:4]))
    assert (found.domains, found.role) == ((), Role(4, 5, 4))


def test_a_name_held_by_half_the_packages_or_less_is_listed_whole() -> None:
    found = listing_of("type", region(PACKAGES[:2]))
    assert (len(found.domains), found.role) == (2, None)


def test_a_role_with_a_class_named_after_the_term_in_one_package_lists_that_domain_only() -> None:
    texts = region(PACKAGES[:4]) | {"src/shop/stock/types.py": "class Type:\n    id: int\n"}
    found = listing_of("type", texts)
    assert ([each.path for each in found.domains], found.role) == (
        ["src/shop/stock"],
        Role(4, 5, 3),
    )


def test_a_name_that_every_holder_gives_a_class_is_no_role() -> None:
    found = listing_of("type", region(PACKAGES[:4], source="class Type: ...\n"))
    assert (len(found.domains), found.role) == (4, None)


def test_a_loose_module_of_the_top_package_holds_no_file_and_is_no_package_of_the_count() -> None:
    texts = region(PACKAGES[:1]) | {"src/shop/types.py": "class Other: ...\n"}
    assert listing_of("type", texts).role is None


def test_the_files_that_are_not_valid_python_are_named_unread() -> None:
    texts = region(PACKAGES[:1], source="class Type(:\n")
    assert listing_of("type", texts).unread == ("src/shop/billing/types.py",)


def test_a_source_with_no_package_has_no_role() -> None:
    assert listing_of("type", {"src/shop/types.py": "class Other: ...\n"}).role is None
