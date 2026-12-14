"""The Mermaid flowchart of the terms of fgraph terms: its nodes, its edges and their order."""

from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.across.term_mermaid import terms_mermaid
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store, TermStore
from flowgraph.term import Term, TermNotFoundError, make_term, relate

pytestmark = pytest.mark.view

ADDED = datetime(2026, 1, 1, tzinfo=UTC)
INVOICE = make_term("invoice", "a bill issued to a customer for goods or services", ADDED)
CREDIT_NOTE = relate(
    make_term("credit-note", "an invoice that refunds an earlier one", ADDED), "is-a", "invoice"
)
LINE = relate(make_term("invoice-line", "one item of an invoice", ADDED), "part-of", "invoice")
DIAGRAM = (
    "flowchart TD\n"
    '  t_credit_note["credit-note"]\n'
    '  t_invoice["invoice"]\n'
    '  t_invoice_line["invoice-line"]\n'
    "  t_credit_note -->|is-a| t_invoice\n"
    "  t_invoice_line -->|part-of| t_invoice\n"
)


def never(*_: object) -> Never:
    """A read or a write of the record that a diagram never asks for."""
    raise AssertionError("a diagram reads the terms it draws and nothing else")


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


def test_the_diagram_holds_one_node_per_term_and_one_edge_per_relation() -> None:
    assert terms_mermaid(store([INVOICE, CREDIT_NOTE, LINE])) == DIAGRAM


def test_a_record_with_no_term_prints_the_first_line_alone() -> None:
    assert terms_mermaid(store([])) == "flowchart TD\n"


def test_a_name_given_draws_its_node_and_no_edge_to_a_term_not_drawn() -> None:
    assert terms_mermaid(store([INVOICE, CREDIT_NOTE, LINE]), ["invoice"]) == (
        'flowchart TD\n  t_invoice["invoice"]\n'
    )


def test_two_names_given_draw_the_edge_between_them() -> None:
    assert terms_mermaid(store([INVOICE, CREDIT_NOTE, LINE]), ["credit-note", "invoice"]) == (
        'flowchart TD\n  t_credit_note["credit-note"]\n  t_invoice["invoice"]\n'
        "  t_credit_note -->|is-a| t_invoice\n"
    )


def test_a_term_with_an_is_a_and_a_part_of_lists_the_is_a_edge_first() -> None:
    both = relate(
        relate(make_term("line", "one item of an order", ADDED), "part-of", "invoice"),
        "is-a",
        "charge",
    )
    held = [INVOICE, make_term("charge", "an amount due", ADDED), both]
    assert terms_mermaid(store(held)) == (
        "flowchart TD\n"
        '  t_charge["charge"]\n'
        '  t_invoice["invoice"]\n'
        '  t_line["line"]\n'
        "  t_line -->|is-a| t_charge\n"
        "  t_line -->|part-of| t_invoice\n"
    )
