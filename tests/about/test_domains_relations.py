"""The functions that relate a term to another term, read from texts."""

import pytest

from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, Relation, relations_of

pytestmark = pytest.mark.view

VOCABULARY = ["order", "invoice", "parcel"]
ORDER = "class Order:\n    total: int\nclass OrderId: ...\nclass Rate: ...\n"
INVOICE = (
    "from order.order import Order, OrderId, Rate\n"
    "class Invoice:\n    total: int\n"
    "def billed(order: Order, note: str) -> Invoice: ...\n"
    "def priced(rate: Rate) -> int: ...\n"
    "def _hidden(order: Order) -> Invoice: ...\n"
)
PARCEL = "class Parcel:\n    weight: int\ndef weighed(parcel: Parcel) -> int: ...\n"
TEXTS = {
    "src/order/order.py": ORDER,
    "src/invoice/invoice.py": INVOICE,
    "src/parcel/parcel.py": PARCEL,
}
BILLED = Action("src/invoice/invoice.py", "billed", ("Order",), ("Invoice",))


def test_a_function_that_names_a_type_of_each_term_relates_them_with_the_imports_counted() -> None:
    found = relations_of("invoice", VOCABULARY, TEXTS)
    assert found["src/invoice"].links == (Link("order", 3, (BILLED,)),)


def test_a_domain_that_relates_to_the_term_is_named_with_its_functions_and_no_link() -> None:
    found = relations_of("order", VOCABULARY, TEXTS)
    assert found["src/order"] == Relation((), (Relating("src/invoice", (BILLED,)),), 0)


def test_a_term_whose_functions_name_no_type_of_another_term_has_no_link_and_no_relating() -> None:
    assert relations_of("parcel", VOCABULARY, TEXTS)["src/parcel"] == Relation((), (), 0)


def test_a_function_naming_a_type_of_a_module_that_is_the_home_of_no_term_is_not_listed() -> None:
    texts = {**TEXTS, "src/ledger/ledger.py": "class Ledger: ...\n"}
    texts["src/invoice/invoice.py"] += (
        "from ledger.ledger import Ledger\ndef posted(i: Invoice) -> Ledger: ...\n"
    )
    assert relations_of("invoice", VOCABULARY, texts)["src/invoice"].links[0].functions == (BILLED,)


def test_a_name_that_no_import_and_no_definition_accounts_for_is_counted_not_guessed() -> None:
    texts = {**TEXTS, "src/invoice/invoice.py": INVOICE + "def odd(i: Invoice) -> Missing: ...\n"}
    assert relations_of("invoice", VOCABULARY, texts)["src/invoice"].left_out == 1


def test_a_name_imported_from_outside_the_region_or_a_builtin_is_not_counted() -> None:
    texts = {
        **TEXTS,
        "src/invoice/invoice.py": INVOICE
        + "from pathlib import Path\ndef at(i: Invoice) -> Path: ...\n",
    }
    assert relations_of("invoice", VOCABULARY, texts)["src/invoice"].left_out == 0


def test_a_domain_with_no_class_named_after_the_term_has_no_entry() -> None:
    texts = {**TEXTS, "src/order/order.py": "def free() -> int: ...\n"}
    assert relations_of("order", VOCABULARY, texts) == {}


def test_a_home_class_with_the_word_of_the_term_is_a_type_of_it_and_another_class_is_not() -> None:
    texts = {
        **TEXTS,
        "src/invoice/invoice.py": INVOICE + "def lined(i: OrderId, j: Invoice) -> None: ...\n",
    }
    found = relations_of("invoice", VOCABULARY, texts)["src/invoice"].links[0].functions
    assert [each.name for each in found] == ["billed", "lined"]
