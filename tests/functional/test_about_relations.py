"""The criterion of S-0390: fgraph about TERM --domains lists the actions that relate two terms.

Run end to end on a record and the packages order, invoice and parcel in a temporary directory and
the fake of the port of git, tests/functional/fake_git.py; no git process is started.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

TERMS = (("order", "what is bought"), ("invoice", "what is billed"), ("parcel", "what is sent"))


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
    """A record with the terms order, invoice and parcel, and a package for each."""
    path = repo.checkout
    for name, means in TERMS:
        assert fgraph(["add", "term", name, "--means", means], path, repo).status == 0
    write(path, "src/order/order.py", "class Order:\n    total: int\nclass Rate: ...\n")
    write(
        path,
        "src/invoice/invoice.py",
        "from order.order import Order, Rate\n"
        "from ledger.ledger import Ledger\n"
        "class Invoice:\n    total: int\n"
        "def billed(order: Order) -> Invoice: ...\n"
        "def posted(invoice: Invoice) -> Ledger: ...\n",
    )
    write(path, "src/ledger/ledger.py", "class Ledger:\n    entries: int\n")
    write(path, "src/parcel/parcel.py", "class Parcel:\n    weight: int\n")
    return path


def test_a_term_lists_the_other_term_its_functions_name_with_the_names_it_imports_of_it(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "invoice", "--domains"], checkout, repo).out
    assert out.endswith(
        "      no change of state\n"
        "      relates\n"
        "        order  2 names imported\n"
        "          billed  Order -> Invoice\n"
    )


def test_a_term_that_a_domain_relates_to_names_that_domain_and_has_no_line_relating_out(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], checkout, repo).out
    assert out.endswith(
        "      no change of state\n"
        "      related by  src/invoice\n"
        "        billed  Order -> Invoice\n"
    )


def test_a_term_whose_functions_name_no_type_of_another_term_says_it_relates_to_no_other(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "parcel", "--domains"], checkout, repo).out
    assert out.endswith("      no change of state\n      relates to no other term\n")


def test_a_function_that_names_a_type_of_a_module_that_is_the_home_of_no_term_is_not_listed(
    checkout: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "invoice", "--domains"], checkout, repo).out
    assert "posted" not in out


def test_the_json_holds_the_relations_of_each_domain(checkout: Path, repo: FakeGit) -> None:
    about = fgraph(["about", "invoice", "--domains", "--format", "json"], checkout, repo)
    relations = json.loads(about.out)["domains"][0]["relations"]
    assert [(each["term"], each["imports"]) for each in relations["relates"]] == [("order", 2)]
