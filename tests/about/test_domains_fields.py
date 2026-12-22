"""The relations a field holds: a field of a class of a term that names a type of another term."""

import pytest

from flowgraph.about.domains_fields import Held, names_of
from flowgraph.about.domains_moves import Action
from flowgraph.about.domains_relations import Link, Relating, relations_of

pytestmark = pytest.mark.view

VOCABULARY = ["order", "invoice"]
PATH = "src/order/order.py"
INVOICE = "class Invoice:\n    total: int\nclass InvoiceId: ...\nclass Rate: ...\n"
ORDER = (
    "from invoice.invoice import Invoice, InvoiceId, Rate\n"
    "class OrderId: ...\n"
    "class Order:\n    id: OrderId\n    invoice: InvoiceId\n    note: str\n    rate: Rate\n"
    "    again: Order\n"
)


def texts(order: str = ORDER) -> dict[str, str]:
    """The packages order and invoice, the module of order as given."""
    return {PATH: order, "src/invoice/invoice.py": INVOICE}


def held(name: str, annotation: str, owner: str = "Order") -> Held:
    """A field of a class of the module of order."""
    return Held(PATH, owner, name, annotation)


def test_a_field_that_names_a_type_of_another_term_relates_the_two_terms_both_ways() -> None:
    found = relations_of("order", VOCABULARY, texts())["src/order"]
    assert found.links == (Link("invoice", 3, (), (held("invoice", "InvoiceId"),)),)
    other = relations_of("invoice", VOCABULARY, texts())["src/invoice"]
    assert other.related_by == (Relating("src/order", (), (held("invoice", "InvoiceId"),)),)


def test_a_field_of_a_primitive_type_a_type_no_term_names_or_its_own_term_relates_nothing() -> None:
    fields = relations_of("order", VOCABULARY, texts())["src/order"].links[0].fields
    assert [each.name for each in fields] == ["invoice"]


@pytest.mark.parametrize(
    "annotation",
    [
        "tuple[Invoice, ...]",
        "list[Invoice]",
        "Invoice | None",
        "Optional[Invoice]",
        "dict[str, Invoice]",
        "Union[int, Invoice]",
    ],
)
def test_a_type_inside_a_tuple_a_list_an_optional_or_a_union_is_found_as_the_type_alone_is(
    annotation: str,
) -> None:
    order = f"from invoice.invoice import Invoice\nclass Order:\n    held: {annotation}\n"
    found = relations_of("order", VOCABULARY, texts(order))["src/order"]
    assert found.links == (Link("invoice", 1, (), (held("held", annotation),)),)


def test_an_id_typed_str_a_quoted_name_and_a_module_attribute_name_no_type() -> None:
    order = (
        "from invoice import invoice\nclass Order:\n"
        "    by: str\n    quoted: 'Invoice'\n    dotted: invoice.Invoice\n"
    )
    assert relations_of("order", VOCABULARY, texts(order))["src/order"].links == ()


def test_a_field_of_a_class_that_is_no_type_of_the_term_is_not_read() -> None:
    order = ORDER + "class Other:\n    invoice: Invoice\n"
    found = relations_of("order", VOCABULARY, texts(order))["src/order"].links[0].fields
    assert [each.owner for each in found] == ["Order"]


def test_a_method_and_its_annotated_local_are_not_fields() -> None:
    order = (
        "from invoice.invoice import Invoice\nclass Order:\n"
        "    def billed(self) -> Invoice:\n        made: Invoice = self.make()\n"
        "        return made\n"
    )
    assert relations_of("order", VOCABULARY, texts(order))["src/order"].links == ()


def test_a_term_a_function_and_a_field_relate_is_one_link_with_both() -> None:
    order = ORDER + "def billed(order: Order) -> Invoice: ...\n"
    links = relations_of("order", VOCABULARY, texts(order))["src/order"].links
    billed = Action(PATH, "billed", ("Order",), ("Invoice",))
    assert links == (Link("invoice", 3, (billed,), (held("invoice", "InvoiceId"),)),)


def test_a_field_that_names_two_types_of_a_term_is_held_once() -> None:
    order = (
        "from invoice.invoice import Invoice, InvoiceId\n"
        "class Order:\n    both: tuple[Invoice, InvoiceId]\n"
    )
    fields = relations_of("order", VOCABULARY, texts(order))["src/order"].links[0].fields
    assert fields == (held("both", "tuple[Invoice, InvoiceId]"),)


def test_the_names_of_an_annotation_are_in_order_once_and_no_expression_has_none() -> None:
    assert names_of("dict[Invoice, list[Invoice | Rate]]") == ("dict", "Invoice", "list", "Rate")
    assert names_of("not an expression") == ()
