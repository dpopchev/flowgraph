"""A term with a category is no term with no module: the listing and the gaps new since a ref."""

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.shortfall.docs import Doc
from flowgraph.shortfall.document import READERS
from flowgraph.shortfall.model import Kind
from flowgraph.shortfall.modules import Modules, modules_of
from flowgraph.shortfall.since import State, since_output
from flowgraph.store.store import open_files
from flowgraph.term import Term, make_term, write_term
from flowgraph.term.category import Category

pytestmark = pytest.mark.view

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
WIDGET = {"src/app/widget/part.py": "x = 1\n"}
CUSTOMER = {"src/app/customer/part.py": "x = 1\n"}


def term(name: str, category: Category | None = None) -> Term:
    """The term of the name, with the category when one is given."""
    return replace(make_term(name, "m", ADDED), category=category)


def state(terms: list[Term], files: dict[str, str]) -> State:
    """The state of the terms and the Python files given as texts."""
    return State(tuple(terms), modules_of(files))


def text(now: State, then: State) -> tuple[str, int]:
    """What since_output prints in text and the status."""
    return since_output("text", "main", now, then)


def holds_none(path: str) -> bool:
    """A disk on which no path exists."""
    return False


def no_docs() -> list[Doc]:
    """A listing of no docs."""
    return []


def listed(kind: Kind, terms: list[Term], modules: Modules, record: Path) -> list[str]:
    """The subjects the reader of the kind lists over a record of those terms."""
    for each in terms:
        write_term(record, each)
    store = open_files(record)
    return [each.subject for each in READERS[kind](store, holds_none, no_docs, modules)]


def test_the_listing_names_a_term_with_no_category_and_no_module(tmp_path: Path) -> None:
    modules = modules_of(WIDGET)
    assert listed(Kind.TERM_NO_MODULE, [term("customer")], modules, tmp_path) == ["customer"]


def test_the_listing_leaves_out_a_term_with_a_category(tmp_path: Path) -> None:
    modules = modules_of(WIDGET)
    held = [term("customer", Category.ACTOR)]
    assert listed(Kind.TERM_NO_MODULE, held, modules, tmp_path) == []


def test_the_listing_still_names_a_term_with_no_category_beside_one_with_it(
    tmp_path: Path,
) -> None:
    modules = modules_of(WIDGET)
    held = [term("customer", Category.ACTOR), term("invoice")]
    assert listed(Kind.TERM_NO_MODULE, held, modules, tmp_path) == ["invoice"]


def test_a_term_that_nothing_is_about_is_named_with_a_category_or_without(tmp_path: Path) -> None:
    modules = modules_of(WIDGET)
    held = [term("customer", Category.ACTOR), term("invoice")]
    assert listed(Kind.TERM_NOTHING_IS_ABOUT, held, modules, tmp_path) == ["customer", "invoice"]


def test_a_package_named_after_a_term_with_a_category_is_still_found_named(
    tmp_path: Path,
) -> None:
    modules = modules_of(WIDGET | CUSTOMER)
    held = [term("widget"), term("customer", Category.ACTOR)]
    assert listed(Kind.PACKAGE_NO_TERM, held, modules, tmp_path) == []


def test_a_package_named_after_no_term_is_still_a_gap_beside_a_term_with_a_category(
    tmp_path: Path,
) -> None:
    modules = modules_of(WIDGET | CUSTOMER)
    held = [term("widget")]
    assert listed(Kind.PACKAGE_NO_TERM, held, modules, tmp_path) == ["customer"]


def test_a_term_with_a_category_added_since_the_ref_is_no_new_gap() -> None:
    then = state([term("widget")], WIDGET)
    now = state([term("widget"), term("customer", Category.ACTOR)], WIDGET)
    assert text(now, then) == ("no new gap since main\n", 0)


def test_a_term_with_no_category_added_since_the_ref_is_a_new_gap() -> None:
    then = state([term("widget")], WIDGET)
    now = state([term("widget"), term("customer")], WIDGET)
    assert text(now, then) == ("term-no-module (1)\n  customer  m\npackage-no-term (0)\n", 1)


def test_the_same_term_named_before_its_category_and_after_it_is_no_new_gap() -> None:
    then = state([term("widget"), term("customer")], WIDGET)
    now = state([term("widget"), term("customer", Category.ACTOR)], WIDGET)
    assert text(now, then) == ("no new gap since main\n", 0)


def test_the_same_term_with_its_category_taken_back_is_a_new_gap() -> None:
    then = state([term("widget"), term("customer", Category.ACTOR)], WIDGET)
    now = state([term("widget"), term("customer")], WIDGET)
    assert text(now, then) == ("term-no-module (1)\n  customer  m\npackage-no-term (0)\n", 1)


def test_a_term_with_a_category_in_a_ref_with_no_name_under_src_is_no_gap() -> None:
    held = [term("widget"), term("customer", Category.ACTOR)]
    then = state(held, {})
    now = state(held, WIDGET)
    assert text(now, then) == ("no new gap since main\n", 0)
