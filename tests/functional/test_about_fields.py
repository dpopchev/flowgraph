"""The criterion of S-0397: fgraph about TERM --domains lists a relation two terms hold in data.

Run end to end on a record and the packages order, invoice and parcel in a temporary directory and
the fake of the port of git, tests/functional/fake_git.py; no git process is started. The listings
of the first two tests are the example of docs/reference.md and of the guide of the vocabulary.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

TERMS = (
    ("order", "what a customer buys"),
    ("invoice", "what is billed"),
    ("parcel", "what is sent"),
)
ORDER = (
    "from invoice.invoice import InvoiceId\n\n\n"
    "class OrderId: ...\n\n\n"
    "class Order:\n    id: OrderId\n    invoice: InvoiceId\n    note: str\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def write(root: Path, path: str, text: str) -> None:
    """Write the text to the path under root, its folders made."""
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A record with the terms order, invoice and parcel, and a package for each, where no
    function names a type of two terms and an Order holds an InvoiceId."""
    path = repo.checkout
    for name, means in TERMS:
        assert fgraph(["add", "term", name, "--means", means], path, repo).status == 0
    write(path, "src/order/order.py", ORDER)
    write(
        path,
        "src/invoice/invoice.py",
        "class InvoiceId: ...\n\n\nclass Invoice:\n    id: InvoiceId\n",
    )
    write(path, "src/parcel/parcel.py", "class Parcel:\n    weight: int\n")
    return path


def test_a_term_lists_the_term_a_field_of_its_class_names_with_the_field_that_holds_it(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer buys\n"
        "  domains (1)\n"
        "    src/order\n"
        "      home  src/order/\n"
        "        Order  src/order/order.py\n"
        "          id: OrderId\n"
        "          invoice: InvoiceId\n"
        "          note: str\n"
        "      no other state\n"
        "      relates\n"
        "        invoice  1 name imported\n"
        "          Order.invoice: InvoiceId\n",
    )


def test_the_term_the_field_names_lists_the_domain_that_holds_it_with_the_same_field(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "invoice\n"
        "  means  what is billed\n"
        "  domains (1)\n"
        "    src/invoice\n"
        "      home  src/invoice/\n"
        "        Invoice  src/invoice/invoice.py\n"
        "          id: InvoiceId\n"
        "      no other state\n"
        "      related by  src/order\n"
        "        Order.invoice: InvoiceId\n",
    )


def test_a_primitive_field_and_a_field_of_the_type_of_its_own_term_list_nothing(
    checkout: Path, repo: FakeGit
) -> None:
    lines = fgraph(["about", "order", "--domains"], checkout, repo).out.splitlines()
    assert lines[lines.index("      relates") :] == [
        "      relates",
        "        invoice  1 name imported",
        "          Order.invoice: InvoiceId",
    ]


@pytest.mark.parametrize(
    "annotation",
    ["tuple[InvoiceId, ...]", "list[InvoiceId]", "InvoiceId | None", "Optional[InvoiceId]"],
)
def test_a_type_inside_a_tuple_a_list_an_optional_or_a_union_is_found_as_the_type_alone_is(
    checkout: Path, repo: FakeGit, annotation: str
) -> None:
    held = (
        "from typing import Optional\nfrom invoice.invoice import InvoiceId\n\n\n"
        f"class Order:\n    sent: {annotation}\n"
    )
    write(checkout, "src/order/order.py", held)
    out = fgraph(["about", "order", "--domains"], checkout, repo).out
    assert out.endswith(f"        invoice  1 name imported\n          Order.sent: {annotation}\n")


def test_two_terms_a_function_and_a_field_relate_are_listed_once_with_both_under_it(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "src/order/order.py",
        ORDER.replace("import InvoiceId", "import Invoice, InvoiceId")
        + "\n\ndef billed(order: Order) -> Invoice: ...\n",
    )
    out = fgraph(["about", "order", "--domains"], checkout, repo).out
    assert out.endswith(
        "      relates\n"
        "        invoice  2 names imported\n"
        "          billed  Order -> Invoice\n"
        "          Order.invoice: InvoiceId\n"
    )
    assert out.count("        invoice  ") == 1


def test_a_term_no_function_and_no_field_relates_still_says_it_relates_to_no_other_term(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "parcel", "--domains"], checkout, repo).out
    assert out.endswith("      no other state\n      relates to no other term\n")


def test_the_json_holds_the_fields_under_a_key_of_their_own(checkout: Path, repo: FakeGit) -> None:
    about = fgraph(["about", "order", "--domains", "--format", "json"], checkout, repo)
    relations = json.loads(about.out)["domains"][0]["relations"]
    assert relations["relates"] == [
        {
            "term": "invoice",
            "imports": 1,
            "functions": [],
            "folded": 0,
            "fields": [
                {
                    "path": "src/order/order.py",
                    "class": "Order",
                    "name": "invoice",
                    "annotation": "InvoiceId",
                }
            ],
            "fields_folded": 0,
        }
    ]
    other = fgraph(["about", "invoice", "--domains", "--format", "json"], checkout, repo)
    by = json.loads(other.out)["domains"][0]["relations"]["related_by"]
    assert [(each["domain"], each["fields"][0]["name"]) for each in by] == [
        ("src/order", "invoice")
    ]
