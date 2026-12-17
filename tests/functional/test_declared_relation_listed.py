"""The criterion of S-0345: fgraph terms and fgraph graph hold a declared relation in each format.

Run end to end in process on a record in a temporary directory: the terms order and customer,
order is-a customer, the term paid-by of the category relation and gate, a term of the process.
The texts held for a record with no declared relation are those the code printed before the
relation was built.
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
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("amend", "paid-by", "--category", "relation"),
    ("relate", "order", "is-a", "customer"),
)
RELATED = (
    ("relate", "order", "paid-by", "customer"),
    ("relate", "gate", "paid-by", "order"),
)
TRIPLE = {"from": "order", "relation": "paid-by", "to": "customer"}
GATE_TRIPLE = {"from": "gate", "relation": "paid-by", "to": "order"}
TEXT = (
    "project (3)\n  customer  the one who buys\n  order  a purchase\n"
    "  paid-by  the one who pays for it  (relation)\n"
    "process (1)\n  gate  a check before a landing\n"
)
MERMAID = (
    'flowchart TD\n  t_customer["customer"]\n  t_gate["gate"]\n  t_order["order"]\n'
    '  t_paid_by["paid-by"]:::relation\n  t_order -->|is-a| t_customer\n'
)


def listed_term(name: str, means: str, side: str = "project", **more: Any) -> dict[str, Any]:
    """A term as the JSON of fgraph terms lists it."""
    return {"is_a": [], "means": means, "name": name, "part_of": [], "side": side, **more}


def term_node(name: str, meaning: str, side: str = "project") -> dict[str, Any]:
    """The node of a term, as the graph writes it."""
    return {"id": name, "kind": "term", "title": meaning, "bucket": None, "side": side}


CUSTOMER = term_node("customer", "the one who buys")
GATE = term_node("gate", "a check before a landing", "process")
ORDER = term_node("order", "a purchase")
PAID_BY = {**term_node("paid-by", "the one who pays for it"), "category": "relation"}
IS_A = {"kind": "is a", "from": "order", "to": "customer"}
PAID = {"kind": "relation", "from": "order", "to": "customer", "relation": "paid-by"}
GATE_PAID = {"kind": "relation", "from": "gate", "to": "order", "relation": "paid-by"}
LISTED = [
    listed_term("customer", "the one who buys"),
    listed_term("gate", "a check before a landing", "process"),
    listed_term("order", "a purchase", is_a=["customer"]),
    listed_term("paid-by", "the one who pays for it", category="relation"),
]


def graph(nodes: list[dict[str, Any]], edges: list[dict[str, Any]], side: str = "") -> str:
    """The text of fgraph graph of those nodes and edges, cut to the side when one is given."""
    document: dict[str, Any] = {"nodes": nodes, "edges": edges, "knowledge": []}
    return json.dumps({**document, "side": side} if side else document, indent=2) + "\n"


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """The record before the relation."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


@pytest.fixture
def record(plain: Path) -> Path:
    """The record with order paid-by customer and gate paid-by order."""
    for argv in RELATED:
        run(plain, *argv)
    return plain


@pytest.mark.parametrize(
    ("argv", "whole"),
    [
        (("terms",), TEXT),
        (("terms", "--format", "json"), json.dumps(LISTED, indent=2, sort_keys=True) + "\n"),
        (("terms", "--format", "mermaid"), MERMAID),
        (("graph",), graph([CUSTOMER, GATE, ORDER, PAID_BY], [IS_A])),
        (("graph", "--side", "project"), graph([CUSTOMER, ORDER, PAID_BY], [IS_A], "project")),
        (("graph", "--side", "process"), graph([GATE], [], "process")),
    ],
    ids=["text", "json", "mermaid", "graph", "graph-project", "graph-process"],
)
def test_a_record_with_no_declared_relation_prints_what_it_printed_before(
    plain: Path, argv: tuple[str, ...], whole: str
) -> None:
    assert run(plain, *argv) == whole


def test_the_text_of_terms_prints_it_under_the_term_it_starts_from(record: Path) -> None:
    assert run(record, "terms") == TEXT.replace(
        "  order  a purchase\n", "  order  a purchase\n    order paid-by customer\n"
    ).replace("landing\n", "landing\n    gate paid-by order\n")


@pytest.mark.parametrize(
    ("name", "whole"),
    [
        ("order", "project (1)\n  order  a purchase\n    order paid-by customer\n"),
        ("customer", "project (1)\n  customer  the one who buys\n"),
    ],
    ids=["the-term-it-starts-from", "the-term-it-ends-on"],
)
def test_the_text_of_terms_of_a_name_given_prints_it_under_the_term_it_starts_from(
    record: Path, name: str, whole: str
) -> None:
    assert run(record, "terms", name) == whole


def test_the_json_of_terms_holds_it_on_the_term_it_starts_from_alone(record: Path) -> None:
    listed: list[dict[str, Any]] = json.loads(run(record, "terms", "--format", "json"))
    assert {term["name"]: term.get("relations") for term in listed} == {
        "customer": None,
        "gate": [GATE_TRIPLE],
        "order": [TRIPLE],
        "paid-by": None,
    }


def test_the_json_of_terms_of_a_name_given_holds_it(record: Path) -> None:
    listed: list[dict[str, Any]] = json.loads(run(record, "terms", "order", "--format", "json"))
    assert listed == [listed_term("order", "a purchase", is_a=["customer"], relations=[TRIPLE])]


def test_the_mermaid_of_terms_draws_it_labelled_by_its_name(record: Path) -> None:
    assert run(record, "terms", "--format", "mermaid") == (
        MERMAID + "  t_gate -->|paid-by| t_order\n  t_order -->|paid-by| t_customer\n"
    )


def test_the_mermaid_of_terms_of_the_names_given_draws_it(record: Path) -> None:
    assert run(record, "terms", "order", "customer", "--format", "mermaid") == (
        'flowchart TD\n  t_customer["customer"]\n  t_order["order"]\n'
        "  t_order -->|is-a| t_customer\n  t_order -->|paid-by| t_customer\n"
    )


def test_the_mermaid_of_terms_draws_no_edge_to_a_term_not_drawn(record: Path) -> None:
    assert run(record, "terms", "order", "--format", "mermaid") == (
        'flowchart TD\n  t_order["order"]\n'
    )


def test_the_graph_holds_it_as_an_edge_of_the_kind_relation_with_its_name(record: Path) -> None:
    assert run(record, "graph") == graph([CUSTOMER, GATE, ORDER, PAID_BY], [IS_A, GATE_PAID, PAID])


def test_the_graph_of_the_project_side_keeps_it(record: Path) -> None:
    assert run(record, "graph", "--side", "project") == graph(
        [CUSTOMER, {**GATE, "outside": True}, ORDER, PAID_BY], [IS_A, GATE_PAID, PAID], "project"
    )


def test_the_graph_of_the_process_side_keeps_it_from_a_term_of_the_process(record: Path) -> None:
    assert run(record, "graph", "--side", "process") == graph(
        [GATE, {**ORDER, "outside": True}], [GATE_PAID], "process"
    )


@pytest.fixture
def about(record: Path) -> Path:
    """The record with a relation named about, order about customer."""
    run(record, "add", "term", "about", "--means", "what a thing concerns")
    run(record, "amend", "about", "--category", "relation")
    run(record, "relate", "order", "about", "customer")
    return record


def test_a_relation_named_as_a_kind_of_edge_is_of_the_kind_relation(about: Path) -> None:
    edges = json.loads(run(about, "graph"))["edges"]
    assert [edge for edge in edges if "about" in edge.values()] == [
        {"kind": "relation", "from": "order", "to": "customer", "relation": "about"}
    ]


def test_a_relation_named_about_does_not_make_its_end_a_term_something_is_about(
    about: Path,
) -> None:
    kinds = json.loads(fgraph(["shortfall", "--format", "json"], about).out)["kinds"]
    found = next(each["found"] for each in kinds if each["kind"] == "term-nothing-is-about")
    assert "customer" in [each["subject"] for each in found]
