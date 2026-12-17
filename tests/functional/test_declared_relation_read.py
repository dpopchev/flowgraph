"""The criterion of S-0345: fgraph about and fgraph show read a declared relation from each term.

Run end to end in process on a record in a temporary directory: the terms order and customer,
the term paid-by of the category relation, and a work item and a decision about customer that
--through must not reach across the relation. The texts held for a record with no declared
relation are those the code printed before the relation was built.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

SCRIPT = (
    ("add", "term", "order", "--means", "a purchase"),
    ("add", "term", "customer", "--means", "the one who buys"),
    ("add", "term", "paid-by", "--means", "the one who pays for it"),
    ("amend", "paid-by", "--category", "relation"),
    ("add", "story", "Customers pay", "--given", "a", "--when", "b", "--then", "c"),
    ("amend", "S-0001", "--about", "customer"),
    ("note", "S-0001", "--decision", "a customer pays first", "--about", "customer"),
)
RELATE = ("relate", "order", "paid-by", "customer")
TRIPLE = {"from": "order", "relation": "paid-by", "to": "customer"}
LINE = "  relation  order paid-by customer\n"
BEFORE = "order\n  means  a purchase\n  added  2026-01-01 UTC\n"
ORDER = "order\n  means  a purchase\n  relation  order paid-by customer\n  added  2026-01-01 UTC\n"
ORDER_JSON = (
    '{\n  "added": "2026-01-01T00:00:00+00:00",\n  "is_a": [],\n  "items": [],\n'
    '  "kind": "term",\n  "kinds": [],\n  "knowledge": [],\n  "meaning": "a purchase",\n'
    '  "name": "order",\n  "part_of": [],\n  "parts": []\n}\n'
)


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


def held(record: Path, *argv: str) -> dict[str, Any]:
    """The JSON document the command prints."""
    return json.loads(run(record, *argv, "--format", "json"))


def relation_lines(text: str) -> list[str]:
    """The lines of a text that print a declared relation."""
    return [line for line in text.splitlines() if line.startswith("  relation  ")]


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """The record before the relation."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


@pytest.fixture
def record(plain: Path) -> Path:
    """The record with order paid-by customer."""
    run(plain, *RELATE)
    return plain


@pytest.mark.parametrize(
    ("argv", "whole"),
    [
        (("show", "order"), BEFORE),
        (("about", "order"), BEFORE),
        (("show", "order", "--format", "json"), ORDER_JSON),
    ],
    ids=["show", "about", "show-json"],
)
def test_a_record_with_no_declared_relation_prints_what_it_printed_before(
    plain: Path, argv: tuple[str, ...], whole: str
) -> None:
    assert run(plain, *argv) == whole


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_about_of_a_term_with_none_holds_no_key_relations_in_json(plain: Path, name: str) -> None:
    assert "relations" not in held(plain, "about", name)


def test_about_prints_the_relation_on_the_term_it_starts_from(record: Path) -> None:
    assert run(record, "about", "order") == ORDER


@pytest.mark.parametrize("name", ["customer", "paid-by"], ids=["its-end", "its-name"])
def test_about_prints_the_relation_on_each_other_term_it_names(record: Path, name: str) -> None:
    assert relation_lines(run(record, "about", name)) == [LINE.rstrip("\n")]


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_the_json_of_about_holds_it_on_each_of_the_three(record: Path, name: str) -> None:
    assert held(record, "about", name)["relations"] == [TRIPLE]


def test_show_prints_it_as_about_does(record: Path) -> None:
    assert run(record, "show", "order") == ORDER


@pytest.mark.parametrize("name", ["customer", "paid-by"], ids=["its-end", "its-name"])
def test_show_prints_it_on_each_other_term_it_names(record: Path, name: str) -> None:
    assert relation_lines(run(record, "show", name)) == [LINE.rstrip("\n")]


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_the_json_of_show_holds_it_on_each_of_the_three(record: Path, name: str) -> None:
    assert held(record, "show", name)["relations"] == [TRIPLE]


def test_a_relation_of_a_term_to_itself_is_printed_once(record: Path) -> None:
    run(record, "relate", "order", "paid-by", "order")
    assert relation_lines(run(record, "about", "order")) == [
        "  relation  order paid-by customer",
        "  relation  order paid-by order",
    ]


def test_a_relation_of_a_term_to_itself_is_held_once_in_json(record: Path) -> None:
    run(record, "relate", "order", "paid-by", "order")
    assert held(record, "about", "order")["relations"] == [
        TRIPLE,
        {"from": "order", "relation": "paid-by", "to": "order"},
    ]


@pytest.mark.parametrize(
    ("kind", "reached"),
    [("is-a", True), ("paid-by", False)],
    ids=["is-a-reaches-it", "the-declared-relation-does-not"],
)
def test_through_reads_the_decision_about_customer_across_is_a_alone(
    plain: Path, kind: str, reached: bool
) -> None:
    run(plain, "relate", "order", kind, "customer")
    assert ("S-0001#1" in run(plain, "about", "order", "--through")) is reached


@pytest.mark.parametrize(
    ("kind", "reached"),
    [("is-a", True), ("paid-by", False)],
    ids=["is-a-reaches-it", "the-declared-relation-does-not"],
)
def test_about_of_two_terms_at_once_reads_the_decision_across_is_a_alone(
    plain: Path, kind: str, reached: bool
) -> None:
    run(plain, "relate", "order", kind, "customer")
    out = run(plain, "about", "order", "paid-by", "--through")
    assert ("S-0001#1" in out) is reached


def test_about_of_order_lists_no_item_of_customer(record: Path) -> None:
    assert held(record, "about", "order")["items"] == []


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_no_line_is_printed_once_it_is_taken_back(record: Path, name: str) -> None:
    run(record, *RELATE, "--remove")
    assert relation_lines(run(record, "about", name)) == []


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_no_key_relations_is_held_once_it_is_taken_back(record: Path, name: str) -> None:
    run(record, *RELATE, "--remove")
    assert "relations" not in held(record, "about", name)
