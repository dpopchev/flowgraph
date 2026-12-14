"""The JSON document of fgraph terms: its list, its keys and the choice of its format."""

import json
import re
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_document import TermsFormatError, terms_json, terms_output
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


def test_terms_json_lists_the_terms_by_name() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert [t["name"] for t in json.loads(terms_json(held))] == ["credit-note", "invoice"]


def test_a_term_is_listed_with_its_name_meaning_is_a_and_part_of() -> None:
    assert json.loads(terms_json(store([INVOICE, CREDIT_NOTE])))[0] == {
        "name": "credit-note",
        "means": "an invoice that refunds an earlier one",
        "is_a": ["invoice"],
        "part_of": [],
        "side": "project",
    }


def test_a_part_of_is_listed_under_part_of() -> None:
    assert json.loads(terms_json(store([INVOICE, LINE])))[1]["part_of"] == ["invoice"]


def test_no_term_is_the_empty_list() -> None:
    assert terms_json(store([])) == "[]\n"


def test_terms_output_gives_the_text_by_default() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert terms_output("text", held) == terms_text(held)


def test_terms_output_of_json_is_terms_json() -> None:
    held = store([INVOICE, CREDIT_NOTE])
    assert terms_output("json", held) == terms_json(held)


def test_another_format_is_refused_naming_both() -> None:
    with pytest.raises(
        TermsFormatError,
        match=re.escape("--format 'xml' is not text, json or mermaid, the three formats of terms"),
    ):
        terms_output("xml", store([]))
