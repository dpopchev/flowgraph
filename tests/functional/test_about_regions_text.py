"""The criterion of S-0391: a region the configuration lists is read by fgraph about TERM --domains
as the source folder is, a folder of text files included, and the references and the inputs
between the folders are listed as `relates` and `related by`.

Run end to end on a record and a repository with no source folder, a folder handbook with 10_order
and 20_invoice of text files beside a folder lib with a Python package, on the fake of the port of
git, tests/functional/fake_git.py; no git process is started.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.record import CONFIG
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ORDER = ["add", "term", "order", "--means", "what a customer asks for"]
INVOICE = ["add", "term", "invoice", "--means", "what a customer is asked to pay"]
LIB = "class Order:\n    id: str\n    total: int\n"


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
    """A record with the terms order and invoice, a repository with no source folder, and the
    regions set to handbook and lib: the text of 20_invoice refers to the label of 10_order, and lib
    holds a module order."""
    path = repo.checkout
    for argv in (ORDER, INVOICE):
        assert fgraph(argv, path, repo).status == 0
    write(path, "handbook/10_order/a.tex", "\\section{Order}\\label{sec:order}\n")
    write(
        path,
        "handbook/20_invoice/a.tex",
        "\\section{Invoice}\\label{sec:invoice}\\ref{sec:order}\n",
    )
    write(path, "lib/shop/order.py", LIB)
    assert fgraph(["config", "set", "about.regions", "handbook, lib"], path, repo).status == 0
    return path


def test_order_lists_the_folder_and_the_module_and_names_invoice_as_the_domain_that_refers(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer asks for\n"
        "  domains (2)\n"
        "    handbook/10_order\n"
        "      home  handbook/10_order/\n"
        "        headings\n"
        "          Order\n"
        "        labels\n"
        "          sec:order\n"
        "      related by  handbook/20_invoice\n"
        "        sec:order\n"
        "    lib/shop/order.py\n"
        "      home  lib/shop/order.py\n"
        "        Order\n"
        "          id: str\n"
        "          total: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_invoice_names_order_as_the_domain_it_refers_to_by_the_label_and_the_input(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "handbook/10_order/price.tex", "\\section{Price}\n")
    write(
        checkout,
        "handbook/20_invoice/a.tex",
        "\\section{Invoice}\\label{sec:invoice}\\ref{sec:order}\\input{price}\n",
    )
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "invoice\n"
        "  means  what a customer is asked to pay\n"
        "  domains (1)\n"
        "    handbook/20_invoice\n"
        "      home  handbook/20_invoice/\n"
        "        headings\n"
        "          Invoice\n"
        "        labels\n"
        "          sec:invoice\n"
        "      relates\n"
        "        order  1 label referred, 1 input\n"
        "          sec:order\n"
        "          input  handbook/10_order/price.tex\n",
    )


def test_the_json_listing_holds_the_references_of_each_domain(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "invoice", "--domains", "--format", "json"], checkout, repo)
    [domain] = json.loads(about.out)["domains"]
    assert domain["references"]["relates"] == [
        {
            "term": "order",
            "labels": ["sec:order"],
            "labels_folded": 0,
            "inputs": [],
            "inputs_folded": 0,
        }
    ]
    by = json.loads(fgraph(["about", "order", "--domains", "--format", "json"], checkout, repo).out)
    assert [one["domain"] for one in by["domains"][0]["references"]["related_by"]] == [
        "handbook/20_invoice"
    ]


def test_a_file_git_ignores_inside_a_region_is_in_no_listing_and_relates_nothing(
    checkout: Path, repo: FakeGit
) -> None:
    repo.ignore("build")
    write(checkout, "handbook/10_order/build/a.tex", "\\label{sec:draft}\\ref{sec:invoice}\n")
    write(checkout, "handbook/20_invoice/build/a.tex", "\\ref{sec:draft}\n")
    for term in ("order", "invoice"):
        about = fgraph(["about", term, "--domains"], checkout, repo)
        assert "sec:draft" not in about.out and "build" not in about.out
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    assert "related by" not in about.out


def test_with_the_key_not_set_the_source_folder_is_the_one_region(repo: FakeGit) -> None:
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(path, "src/shop/order.py", LIB)
    write(path, "handbook/10_order/a.tex", "\\section{Order}\n")
    about = fgraph(["about", "order", "--domains"], path, repo)
    assert (about.status, about.out.splitlines()[3]) == (0, "    src/shop/order.py")
    assert "handbook" not in about.out


def test_a_repository_with_no_source_folder_and_no_key_says_it_holds_no_region(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(path, "handbook/10_order/a.tex", "\\section{Order}\n")
    about = fgraph(["about", "order", "--domains"], path, repo)
    assert (about.status, about.out) == (
        0,
        "no region: no file in src/ (about.regions lists the regions)\n",
    )


def test_a_region_that_is_no_folder_is_refused_and_the_key_is_not_written(
    checkout: Path, repo: FakeGit
) -> None:
    refused = fgraph(["config", "set", "about.regions", "handbook, nowhere"], checkout, repo)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        'fgraph: error: about.regions is "handbook, nowhere": nowhere is no folder of the'
        " repository root",
    )
    assert "nowhere" not in (checkout / ".fgraph" / CONFIG).read_text(encoding="utf-8")


def test_a_folder_with_both_text_and_python_relates_by_both_under_one_relates_line(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "handbook/20_invoice/invoice.py",
        "from shop.order import Order\n\n\nclass Invoice:\n    total: int\n\n\n"
        "def billed(order: Order) -> Invoice: ...\n",
    )
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    lines = about.out.splitlines()
    assert about.status == 0
    assert lines.count("      relates") == 1
    after = lines[lines.index("      relates") + 1 :]
    assert after[0].startswith("        order  ") and "imported" in after[0]
    assert "          billed  Order -> Invoice" in after
    assert "        order  1 label referred" in after
    assert lines.index("          billed  Order -> Invoice") < lines.index(
        "        order  1 label referred"
    )
