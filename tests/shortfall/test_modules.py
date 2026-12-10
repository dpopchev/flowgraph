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
