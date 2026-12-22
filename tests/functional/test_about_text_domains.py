"""The criterion of S-0396: fgraph about TERM --domains lists a folder of text files named after
the term as a domain, with its headings and its labels.

Run end to end on a record and a repository of text, a folder handbook with 10_order and
20_invoice beside a folder lib with a Python package, on the fake of the port of git.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ORDER = ["add", "term", "order", "--means", "what a customer asks for"]
INVOICE = ["add", "term", "invoice", "--means", "what a customer is asked to pay"]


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
    """A record with the terms order and invoice, and a repository with no source folder: the
    folders handbook/10_order and handbook/20_invoice of text files, and lib/shop with a module
    order; the regions are handbook and lib."""
    path = repo.checkout
    for argv in (ORDER, INVOICE):
        assert fgraph(argv, path, repo).status == 0
    write(path, "handbook/10_order/a.tex", "\\section{Order}\\label{sec:order}\n")
    write(path, "handbook/20_invoice/a.tex", "\\section{Invoice}\\label{sec:invoice}\n")
    write(path, "lib/shop/order.py", "class Order:\n    id: str\n    total: int\n")
    assert fgraph(["config", "set", "about.regions", "handbook, lib"], path, repo).status == 0
    return path


def test_order_lists_the_folder_with_its_heading_and_label_and_the_module_with_its_fields(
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
        "    lib/shop/order.py\n"
        "      home  lib/shop/order.py\n"
        "        Order\n"
        "          id: str\n"
        "          total: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_invoice_lists_its_folder_alone(checkout: Path, repo: FakeGit) -> None:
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
        "          sec:invoice\n",
    )


def test_more_than_ten_headings_show_the_first_ten_and_the_count_of_the_rest(
    checkout: Path, repo: FakeGit
) -> None:
    write(
        checkout,
        "handbook/20_invoice/more.tex",
        "".join(f"\\section{{S{index:02d}}}\n" for index in range(10)),
    )
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    assert "          S08\n          1 more headings\n" in about.out


def test_a_text_file_git_ignores_is_not_read(checkout: Path, repo: FakeGit) -> None:
    repo.ignore("draft.tex")
    write(checkout, "handbook/10_order/draft.tex", "\\section{Draft}\\label{sec:draft}\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert "Draft" not in about.out and "sec:draft" not in about.out


def test_a_folder_with_text_and_python_is_one_domain_that_shows_both_reads(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "handbook/10_order/order.py", "class Order:\n    id: str\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert "  domains (2)\n" in about.out
    assert (
        "      home  handbook/10_order/\n"
        "        headings\n"
        "          Order\n"
        "        labels\n"
        "          sec:order\n"
        "        Order  handbook/10_order/order.py\n"
        "          id: str\n"
    ) in about.out


def test_a_repository_whose_regions_hold_no_text_file_lists_what_it_listed(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(path, "src/shop/order.py", "class Order:\n    id: str\n")
    about = fgraph(["about", "order", "--domains"], path, repo)
    assert about.out == (
        "order\n"
        "  means  what a customer asks for\n"
        "  domains (1)\n"
        "    src/shop/order.py\n"
        "      home  src/shop/order.py\n"
        "        Order\n"
        "          id: str\n"
        "      no other state\n"
        "      relates to no other term\n"
    )
