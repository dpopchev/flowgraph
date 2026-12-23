"""The criterion of S-0400: fgraph about TERM --domains prints a field several classes of one term
repeat once, with the count of the classes.

Run end to end on a record and the packages order, invoice and box in a temporary directory and the
fake of the port of git, tests/functional/fake_git.py; no git process is started. The classes
Order, PackedOrder and SentOrder hold the field invoice, and PackedOrder holds box alone.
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
    ("box", "what holds a packed order"),
)
ORDER = (
    "from invoice.invoice import InvoiceId\nfrom box.box import Box\n\n\n"
    "class OrderId: ...\n\n\n"
    "class Order:\n    id: OrderId\n    invoice: InvoiceId\n    note: str\n\n\n"
    "class PackedOrder:\n    invoice: InvoiceId\n    box: Box\n\n\n"
    "class SentOrder:\n    invoice: InvoiceId\n"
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
    """A record with the terms order, invoice and box, and the packages of the made-up repo."""
    path = repo.checkout
    for name, means in TERMS:
        assert fgraph(["add", "term", name, "--means", means], path, repo).status == 0
    write(path, "src/order/order.py", ORDER)
    write(
        path,
        "src/invoice/invoice.py",
        "class InvoiceId: ...\n\n\nclass Invoice:\n    id: InvoiceId\n",
    )
    write(path, "src/box/box.py", "class Box:\n    size: int\n")
    return path


def test_a_field_three_classes_of_the_term_repeat_is_one_line_with_the_count_of_the_classes(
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
        "          invoice: InvoiceId  in 3 classes\n"
        "        box  1 name imported\n"
        "          PackedOrder.box: Box\n",
    )


def test_a_field_one_class_alone_holds_is_printed_as_today_with_its_class(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "box", "--domains"], checkout, repo).out
    assert out.endswith("      related by  src/order\n        PackedOrder.box: Box\n")


def test_the_term_the_field_names_lists_the_domain_of_the_classes_with_the_same_one_line(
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
        "        invoice: InvoiceId  in 3 classes\n",
    )


def test_two_fields_of_one_name_with_different_annotations_are_two_lines_with_their_classes(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "src/order/order.py",
        ORDER.replace("import InvoiceId\n", "import Invoice, InvoiceId\n")
        + "\n\nclass ReturnedOrder:\n    invoice: Invoice\n",
    )
    out = fgraph(["about", "order", "--domains"], checkout, repo).out
    assert (
        "        invoice  2 names imported\n"
        "          invoice: InvoiceId  in 3 classes\n"
        "          ReturnedOrder.invoice: Invoice\n"
    ) in out


def test_the_fold_after_five_counts_the_lines_printed_and_the_json_keeps_each_field(
    checkout: Path, repo: FakeGit
) -> None:
    fields = "".join(f"    first{place}: Invoice\n" for place in range(5))
    write(
        checkout,
        "src/order/order.py",
        ORDER.replace("import InvoiceId\n", "import Invoice, InvoiceId\n")
        + "\n\nclass ReturnedOrder:\n"
        + fields,
    )
    out = fgraph(["about", "order", "--domains"], checkout, repo).out
    lines = out.splitlines()
    start = lines.index("        invoice  2 names imported")
    assert lines[start + 1 : start + 7] == [
        "          invoice: InvoiceId  in 3 classes",
        "          ReturnedOrder.first0: Invoice",
        "          ReturnedOrder.first1: Invoice",
        "          ReturnedOrder.first2: Invoice",
        "          ReturnedOrder.first3: Invoice",
        "          1 more field",
    ]
    document = fgraph(["about", "order", "--domains", "--format", "json"], checkout, repo)
    relates = json.loads(document.out)["domains"][0]["relations"]["relates"]
    invoice = next(each for each in relates if each["term"] == "invoice")
    assert (len(invoice["fields"]), invoice["fields_folded"]) == (5, 3)
    assert [(each["class"], each["name"]) for each in invoice["fields"]][:3] == [
        ("Order", "invoice"),
        ("PackedOrder", "invoice"),
        ("SentOrder", "invoice"),
    ]
