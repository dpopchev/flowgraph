"""The criterion of S-0402, fgraph about TERM --domains: what is under a path of about.exclude is
not read, a folder covering every file below it and a path naming one file.

Run end to end on a record and a repository with the fake of the port of git: the package shop
holds the packages order, invoice and plumbing; the terms are order and invoice.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

FILES = {
    "src/shop/order/order.py": "class Order:\n    id: str\n    total: int\n",
    "src/shop/invoice/invoice.py": "class Invoice:\n    id: str\n    amount: int\n",
    "src/shop/plumbing/helpers.py": "def pad(text):\n    return text\n",
}
PARCEL = "class Parcel:\n    id: str\n    total: int\n"
NO_HOME = "no domain of src/ holds a home of the term invoice\n"


def fgraph(argv: list[str], repo: FakeGit) -> Outcome:
    """Run the command in the checkout of the repository of the test."""
    return fgraph_on_fake(argv, repo.checkout, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test: the terms order and invoice, the three packages of shop."""
    held = FakeGit(tmp_path / "project")
    for name in ("order", "invoice"):
        added = fgraph(["add", "term", name, "--means", f"a {name}"], held)
        assert added.status == 0
    for path, text in FILES.items():
        (held.checkout / path).parent.mkdir(parents=True, exist_ok=True)
        (held.checkout / path).write_text(text, encoding="utf-8")
    return held


def test_with_the_key_not_set_the_home_of_invoice_is_listed(repo: FakeGit) -> None:
    assert "src/shop/invoice/invoice.py" in fgraph(["about", "invoice", "--domains"], repo).out


def test_with_the_package_excluded_the_term_has_no_home_and_the_exit_is_zero(
    repo: FakeGit,
) -> None:
    fgraph(["config", "set", "about.exclude", "src/shop/plumbing,src/shop/invoice"], repo)
    shown = fgraph(["about", "invoice", "--domains"], repo)
    assert (shown.status, shown.out) == (0, NO_HOME)


def test_a_path_that_names_one_file_leaves_that_file_out(repo: FakeGit) -> None:
    fgraph(["config", "set", "about.exclude", "src/shop/invoice/invoice.py"], repo)
    assert fgraph(["about", "invoice", "--domains"], repo).out == NO_HOME


def test_the_other_term_prints_what_it_printed_without_the_key(repo: FakeGit) -> None:
    before = fgraph(["about", "order", "--domains"], repo).out
    fgraph(["config", "set", "about.exclude", "src/shop/plumbing,src/shop/invoice"], repo)
    assert fgraph(["about", "order", "--domains"], repo).out == before


def test_with_no_term_the_shape_two_domains_hold_is_listed_while_the_key_is_not_set(
    repo: FakeGit,
) -> None:
    (repo.checkout / "src/shop/plumbing/parcel.py").write_text(PARCEL, encoding="utf-8")
    assert "Parcel" in fgraph(["about", "--domains"], repo).out


def test_with_no_term_a_class_under_an_excluded_path_is_not_listed(repo: FakeGit) -> None:
    (repo.checkout / "src/shop/plumbing/parcel.py").write_text(PARCEL, encoding="utf-8")
    fgraph(["config", "set", "about.exclude", "src/shop/plumbing"], repo)
    assert "Parcel" not in fgraph(["about", "--domains"], repo).out
