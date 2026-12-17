"""A relation a user declared: kept in the file of the term it starts from, read back whole."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.term import TermError, make_term, read_term, write_term
from flowgraph.term.declared import declare, followed, naming, undeclare

pytestmark = pytest.mark.edge

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
ORDER = make_term("order", "a purchase", ADDED)
CUSTOMER = make_term("customer", "the one who buys", ADDED)
PAID_BY = make_term("paid-by", "the one who pays for it", ADDED)
FILE = Path("terms") / "order.toml"
HEAD = 'name = "order"\nmeaning = "a purchase"\nadded = 2026-01-01 00:00:00+00:00\n'
PAIRS = (("paid-by", "customer"), ("followed-by", "order"))


def test_a_term_has_no_declared_relation_by_default() -> None:
    assert ORDER.relations == ()


def test_a_term_with_none_is_written_as_it_was(tmp_path: Path) -> None:
    write_term(tmp_path, ORDER)
    assert (tmp_path / FILE).read_text("utf-8") == HEAD


def test_a_declared_relation_is_written_under_the_table_relations(tmp_path: Path) -> None:
    write_term(tmp_path, declare(ORDER, "paid-by", "customer"))
    assert (tmp_path / FILE).read_text("utf-8") == (
        HEAD + '\n[relations]\npaid-by = [\n    "customer",\n]\n'
    )


def test_declared_relations_are_held_grouped_by_name_in_order_of_declaring() -> None:
    held = declare(declare(declare(ORDER, "paid-by", "a"), "ships-to", "b"), "paid-by", "c")
    assert held.relations == (("paid-by", "a"), ("paid-by", "c"), ("ships-to", "b"))


def test_declared_relations_read_back_whole(tmp_path: Path) -> None:
    held = declare(declare(declare(ORDER, "paid-by", "a"), "ships-to", "b"), "paid-by", "c")
    write_term(tmp_path, held)
    assert read_term(tmp_path, "order") == held


def test_a_term_may_be_related_to_itself() -> None:
    assert declare(ORDER, "followed-by", "order").relations == (("followed-by", "order"),)


@pytest.mark.parametrize("relation", ["is-a", "part-of"])
def test_a_kind_fgraph_keeps_is_no_declared_relation(relation: str) -> None:
    with pytest.raises(TermError, match=f"{relation} is a kind fgraph keeps, not a declared"):
        declare(ORDER, relation, "customer")


def test_a_relation_held_already_is_refused() -> None:
    with pytest.raises(TermError, match="order paid-by customer is held already"):
        declare(declare(ORDER, "paid-by", "customer"), "paid-by", "customer")


def test_a_relation_taken_back_leaves_the_rest() -> None:
    held = declare(declare(ORDER, "paid-by", "customer"), "ships-to", "customer")
    assert undeclare(held, "paid-by", "customer").relations == (("ships-to", "customer"),)


def test_a_relation_not_held_taken_back_is_refused() -> None:
    with pytest.raises(TermError, match="order is not paid-by customer"):
        undeclare(ORDER, "paid-by", "customer")


def test_a_rename_follows_the_end_of_a_relation() -> None:
    assert followed(PAIRS, "order", "sale") == (("paid-by", "customer"), ("followed-by", "sale"))


def test_a_rename_follows_the_name_of_a_relation() -> None:
    assert followed(PAIRS, "paid-by", "billed-to") == (
        ("billed-to", "customer"),
        ("followed-by", "order"),
    )


@pytest.mark.parametrize("name", ["customer", "paid-by"])
def test_the_relations_naming_a_term_are_its_own_then_those_to_it_or_by_it(name: str) -> None:
    terms = {
        "order": declare(declare(ORDER, "paid-by", "customer"), "followed-by", "order"),
        "customer": declare(CUSTOMER, "paid-by", "customer"),
        "paid-by": PAID_BY,
    }
    assert naming(name, terms) == [
        ("customer", "paid-by", "customer"),
        ("order", "paid-by", "customer"),
    ]


def test_a_relation_of_a_term_to_itself_names_it_once() -> None:
    terms = {"order": declare(ORDER, "followed-by", "order")}
    assert naming("order", terms) == [("order", "followed-by", "order")]
