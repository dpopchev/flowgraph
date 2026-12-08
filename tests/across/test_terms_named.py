"""The terms of fgraph terms named alone: the listing of the names given, in order, once each."""

import json
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_document import terms_json, terms_output
from flowgraph.across.term_item import terms_text
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store, TermStore
from flowgraph.term import Term, TermNotFoundError, make_term, relate

pytestmark = pytest.mark.view

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
INVOICE = make_term("invoice", "a bill issued to a customer for goods or services", ADDED)
CREDIT_NOTE = relate(
    make_term("credit-note", "an invoice that refunds an earlier one", ADDED), "is-a", "invoice"
)
LINE = relate(make_term("line", "one charge of an invoice", ADDED), "part-of", "invoice")


def never(*_: object) -> Never:
    """A read or a write of the record that a term never asks for."""
    raise AssertionError("a term reads and writes its own file and the names alone")


def store(held: list[Term]) -> Store:
    """The store of a record holding those terms."""

    def load(name: str) -> Term:
        for term in held:
            if term.name == name:
                return term
        raise TermNotFoundError(name)

    return Store(
        find_work_item_rows=lambda _: [],
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
        terms=TermStore(load, never, lambda: [term.name for term in held]),
    )


def test_the_names_are_listed_in_name_order() -> None:
    held = store([INVOICE, CREDIT_NOTE, LINE])
    assert [t["name"] for t in json.loads(terms_json(held, ["line", "invoice"]))] == [
        "invoice",
        "line",
    ]


def test_a_name_given_twice_is_listed_once() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert len(json.loads(terms_json(held, ["invoice", "invoice"]))) == 1


def test_no_name_lists_every_term() -> None:
    held = store([INVOICE, CREDIT_NOTE, LINE])
    assert len(json.loads(terms_json(held, []))) == 3


def test_text_lists_the_named_term_alone() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert terms_text(held, ["invoice"]) == (
        "project (1)\n  invoice  a bill issued to a customer for goods or services\n"
    )


def test_output_of_json_with_names_is_the_json_of_those_names() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert terms_output("json", held, ["credit-note"]) == terms_json(held, ["credit-note"])


def test_a_name_that_is_no_term_is_refused_as_the_term_is_not_found() -> None:
    with pytest.raises(TermNotFoundError):
        terms_json(store([INVOICE]), ["nope"])
