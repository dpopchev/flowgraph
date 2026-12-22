"""The criterion of S-0398: fgraph about --domains with no term lists each shape two domains hold
under different names.

Run end to end on a record and the packages billing, shipping and desk in a temporary directory and
the fake of the port of git, tests/functional/fake_git.py; no git process is started. The listing of
the test of the term is the example of docs/reference.md.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

ORDER = ["add", "term", "order", "--means", "what a customer buys"]
INVOICE = ["add", "term", "invoice", "--means", "what is billed"]
PAIR = "    id: int\n    total: int\n"
NOTE = "class Note:\n    text: str\n    author: str\n"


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
    """A record whose vocabulary is the term order, a Receipt of billing and a Slip of shipping
    with the fields id and total, and a Note of desk with others."""
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(path, "src/billing/receipt.py", f"class Receipt:\n{PAIR}")
    write(path, "src/shipping/slip.py", "class Slip:\n    total: int\n    id: int\n")
    write(path, "src/desk/note.py", NOTE)
    return path


def test_the_shape_is_listed_once_with_the_two_classes_each_by_its_domain_and_its_file(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "shapes under different names (1)\n"
        "  id, total  (2 domains)\n"
        "    Receipt  src/billing  src/billing/receipt.py\n"
        "    Slip  src/shipping  src/shipping/slip.py\n",
    )


def test_a_class_a_term_names_is_listed_with_the_term_beside_it_as_the_page_shows(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(INVOICE, checkout, repo).status == 0
    write(checkout, "src/billing/invoice.py", f"class Invoice:\n{PAIR}")
    (checkout / "src/billing/receipt.py").unlink()
    about = fgraph(["about", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "shapes under different names (1)\n"
        "  id, total  (2 domains)\n"
        "    Invoice  src/billing  src/billing/invoice.py  type of invoice\n"
        "    Slip  src/shipping  src/shipping/slip.py\n",
    )


def test_two_classes_of_one_domain_with_one_shape_and_one_name_in_two_domains_are_not_listed(
    checkout: Path, repo: FakeGit
) -> None:
    for path in ("src/billing/receipt.py", "src/shipping/slip.py"):
        (checkout / path).unlink()
    write(checkout, "src/desk/twins.py", f"class Twin:\n{PAIR}\n\nclass Same:\n{PAIR}")
    write(checkout, "src/billing/twin.py", f"class Twin:\n{PAIR}")
    write(checkout, "src/shipping/twin.py", f"class Twin:\n{PAIR}")
    about = fgraph(["about", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "shapes under different names (1)\n"
        "  id, total  (3 domains)\n"
        "    Twin  src/billing  src/billing/twin.py\n"
        "    Same  src/desk  src/desk/twins.py\n"
        "    Twin  src/desk  src/desk/twins.py\n"
        "    Twin  src/shipping  src/shipping/twin.py\n",
    )


def test_past_ten_shapes_the_rest_is_folded_to_a_count(checkout: Path, repo: FakeGit) -> None:
    for number in range(12):
        fields = f"    a{number:02}: int\n    b{number:02}: int\n"
        write(checkout, f"src/billing/c{number:02}.py", f"class Left{number:02}:\n{fields}")
        write(checkout, f"src/shipping/c{number:02}.py", f"class Right{number:02}:\n{fields}")
    lines = fgraph(["about", "--domains"], checkout, repo).out.splitlines()
    assert (lines[0], lines[-1], len(lines)) == (
        "shapes under different names (13)",
        "  3 more shapes",
        1 + 10 * 3 + 1,
    )


def test_a_repository_with_no_shared_shape_prints_one_line_with_status_zero(
    checkout: Path, repo: FakeGit
) -> None:
    (checkout / "src/shipping/slip.py").unlink()
    about = fgraph(["about", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "no two domains of src/ hold a shape under different names\n",
    )


def test_the_json_holds_the_count_and_each_shape_with_its_classes(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "--domains", "--format", "json"], checkout, repo)
    document = json.loads(about.out)
    assert (about.status, document["kind"], document["count"], document["folded"]) == (
        0,
        "shapes",
        1,
        0,
    )
    shape = document["shapes"][0]
    assert (shape["fields"], shape["domains"], shape["classes_folded"]) == (["id", "total"], 2, 0)
    assert [
        (one["name"], one["domain"], one["path"], one["terms"]) for one in shape["classes"]
    ] == [
        ("Receipt", "src/billing", "src/billing/receipt.py", []),
        ("Slip", "src/shipping", "src/shipping/slip.py", []),
    ]


def test_the_term_with_the_flag_prints_what_it_printed(checkout: Path, repo: FakeGit) -> None:
    write(checkout, "src/billing/order.py", "class Order:\n    total: int\n    paid: bool\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out.splitlines()[:3]) == (
        0,
        ["order", "  means  what a customer buys", "  domains (1)"],
    )


@pytest.mark.parametrize("argv", [["about"], ["about", "--format", "json"], ["about", "--through"]])
def test_no_term_and_no_flag_is_refused_by_the_parser_of_about_with_status_two(
    checkout: Path, repo: FakeGit, argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    about = fgraph(argv, checkout, repo)
    error = capsys.readouterr().err.splitlines()
    assert (about.status, about.out, error[0].startswith("usage: fgraph about"), error[-1]) == (
        2,
        "",
        True,
        "fgraph about: error: the following arguments are required: ID",
    )


def test_a_format_that_is_none_is_refused_as_it_is_with_a_term(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "--domains", "--format", "xml"], checkout, repo)
    assert (about.status, about.out) == (2, "")
