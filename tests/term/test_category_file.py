"""The category of a term: kept in its file only when set, read back whole."""

import tomllib
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.term import TermFileError, make_term, read_term, write_term
from flowgraph.term.category import CATEGORIES, TAKEN_BACK, Category

pytestmark = pytest.mark.edge

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
CUSTOMER = make_term("customer", "the one who buys", ADDED)
FILE = Path("terms") / "customer.toml"
HEAD = 'name = "customer"\nmeaning = "the one who buys"\nadded = 2026-01-01T00:00:00Z\n'
WRITTEN = "2026-01-01 00:00:00+00:00"


def test_the_categories_are_the_four_words_in_order() -> None:
    assert CATEGORIES == ("workflow", "activity", "actor", "relation")


def test_the_word_that_takes_a_category_back_is_none() -> None:
    assert TAKEN_BACK == "none"


def test_a_term_has_no_category_by_default() -> None:
    assert CUSTOMER.category is None


def test_a_term_with_a_category_is_written_with_it(tmp_path: Path) -> None:
    write_term(tmp_path, replace(CUSTOMER, category=Category.ACTOR))
    written = tomllib.loads((tmp_path / FILE).read_text("utf-8"))
    assert written["category"] == "actor"


def test_a_term_with_a_category_reads_back_whole(tmp_path: Path) -> None:
    held = replace(CUSTOMER, category=Category.WORKFLOW)
    write_term(tmp_path, held)
    assert read_term(tmp_path, "customer") == held


def test_a_term_with_no_category_is_written_as_it_was(tmp_path: Path) -> None:
    write_term(tmp_path, CUSTOMER)
    assert (tmp_path / FILE).read_text("utf-8") == HEAD.replace("2026-01-01T00:00:00Z", WRITTEN)


def test_a_file_with_no_category_reads_with_none(tmp_path: Path) -> None:
    (tmp_path / "terms").mkdir()
    (tmp_path / FILE).write_text(HEAD, encoding="utf-8")
    assert read_term(tmp_path, "customer").category is None


def test_a_file_with_another_category_is_refused_naming_the_file(tmp_path: Path) -> None:
    (tmp_path / "terms").mkdir()
    (tmp_path / FILE).write_text(HEAD + 'category = "thing"\n', encoding="utf-8")
    with pytest.raises(TermFileError, match=r"customer\.toml holds no term"):
        read_term(tmp_path, "customer")
