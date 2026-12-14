"""The terms no module is named after and the packages named after no term."""

from pathlib import Path

import pytest

from flowgraph.shortfall.model import Finding
from flowgraph.shortfall.modules import (
    Modules,
    normal,
    packages_no_term,
    read_modules,
    terms_no_module,
)

pytestmark = pytest.mark.view


def test_normal_lowers_reads_hyphen_as_underscore_and_drops_one_trailing_s() -> None:
    assert normal("Work-Items") == "work_item"


def test_a_term_no_name_matches_is_a_finding_with_its_meaning() -> None:
    found = terms_no_module([("ghost", "a spirit")], Modules(frozenset(), frozenset({"other"})))
    assert found == [Finding("ghost", None, "a spirit")]


def test_a_term_a_name_matches_after_normal_is_no_finding() -> None:
    found = terms_no_module([("work-item", "m")], Modules(frozenset(), frozenset({"work_items"})))
    assert found == []


def test_terms_no_module_are_sorted_by_name() -> None:
    found = terms_no_module([("b", ""), ("a", "")], Modules(frozenset(), frozenset()))
    assert [each.subject for each in found] == ["a", "b"]


def test_a_package_no_term_matches_is_a_finding() -> None:
    found = packages_no_term(["term"], Modules(frozenset({"parser", "terms"}), frozenset()))
    assert found == [Finding("parser", None, "")]


def test_a_src_less_root_knows_nothing(tmp_path: Path) -> None:
    assert read_modules(tmp_path) == Modules(frozenset(), frozenset())


@pytest.mark.edge
def test_read_modules_reads_packages_and_names_and_skips_underscore_and_dot(
    tmp_path: Path,
) -> None:
    (tmp_path / "src/pkg/shortfall/deep").mkdir(parents=True)
    (tmp_path / "src/pkg/shortfall/deep/leaf.py").write_text("")
    (tmp_path / "src/pkg/__pycache__").mkdir()
    (tmp_path / "src/pkg/.hidden").mkdir()
    (tmp_path / "src/pkg/_private.py").write_text("")
    assert read_modules(tmp_path) == Modules(
        frozenset({"shortfall"}), frozenset({"pkg", "shortfall", "deep", "leaf"})
    )


def modules_of(types: dict[str, set[str]]) -> Modules:
    """Modules that name only the types given, by module or folder name."""
    return Modules(
        frozenset(), frozenset(types), {name: frozenset(each) for name, each in types.items()}
    )


def test_a_part_whose_type_is_in_the_module_of_its_whole_is_no_finding() -> None:
    found = terms_no_module(
        [("order-line", "m")],
        modules_of({"order": {"Order", "OrderLine"}}),
        {"order-line": ["order"]},
    )
    assert found == []


def test_a_part_whose_type_the_module_of_its_whole_lacks_is_a_finding() -> None:
    found = terms_no_module(
        [("order-tag", "m")], modules_of({"order": {"Order"}}), {"order-tag": ["order"]}
    )
    assert found == [Finding("order-tag", None, "m")]


def test_a_part_covered_by_a_whole_further_up_is_no_finding() -> None:
    found = terms_no_module(
        [("line-note", "m")],
        modules_of({"order": {"LineNote"}, "order_line": set()}),
        {"line-note": ["order-line"], "order-line": ["order"]},
    )
    assert found == []


def test_a_part_of_two_wholes_is_covered_by_either() -> None:
    found = terms_no_module(
        [("tag", "m")], modules_of({"b": set(), "c": {"Tag"}}), {"tag": ["b", "c"]}
    )
    assert found == []


def test_a_part_with_a_module_of_its_own_is_no_finding() -> None:
    modules = Modules(frozenset(), frozenset({"tag"}))
    assert terms_no_module([("tag", "m")], modules, {"tag": ["order"]}) == []


def test_read_modules_reads_the_classes_of_a_module_and_of_a_folder_whole(
    tmp_path: Path,
) -> None:
    (tmp_path / "src/pkg/order/deep").mkdir(parents=True)
    (tmp_path / "src/pkg/order/deep/leaf.py").write_text("class Leaf: ...\n")
    (tmp_path / "src/pkg/order/__init__.py").write_text("class Hidden: ...\n")
    (tmp_path / "src/pkg/plain.py").write_text("class Plain:\n    class Inner: ...\n")
    (tmp_path / "src/pkg/empty.py").write_text("x = 1\n")
    assert read_modules(tmp_path).types == {
        "pkg": frozenset({"Leaf", "Plain"}),
        "order": frozenset({"Leaf"}),
        "deep": frozenset({"Leaf"}),
        "leaf": frozenset({"Leaf"}),
        "plain": frozenset({"Plain"}),
    }


@pytest.mark.edge
def test_read_modules_skips_a_file_that_is_not_valid_python(tmp_path: Path) -> None:
    (tmp_path / "src/pkg").mkdir(parents=True)
    (tmp_path / "src/pkg/broken.py").write_text("class (:\n")
    (tmp_path / "src/pkg/fine.py").write_text("class Fine: ...\n")
    assert read_modules(tmp_path).types == {"pkg": frozenset({"Fine"}), "fine": frozenset({"Fine"})}
