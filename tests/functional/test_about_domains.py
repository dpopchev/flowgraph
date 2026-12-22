"""The criterion of S-0387: fgraph about TERM --domains lists each domain that holds a home of it.

Run end to end on a record and two packages in a temporary directory and the fake of the port of
git, tests/functional/fake_git.py; no git process is started.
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
    """A record with the terms order and invoice, and the packages billing and shipping."""
    path = repo.checkout
    for argv in (ORDER, INVOICE):
        assert fgraph(argv, path, repo).status == 0
    write(path, "src/billing/order.py", "class Order:\n    total: int\n    paid: bool\n")
    write(path, "src/shipping/order.py", "class Order:\n    address: str\n    total: int\n")
    return path


def test_each_domain_is_a_block_with_its_path_its_home_and_the_fields_in_order(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer buys\n"
        "  domains (2)\n"
        "    src/billing\n"
        "      home  src/billing/order.py\n"
        "        Order\n"
        "          total: int\n"
        "          paid: bool\n"
        "    src/shipping\n"
        "      home  src/shipping/order.py\n"
        "        Order\n"
        "          address: str\n"
        "          total: int\n",
    )


def test_past_ten_domains_the_rest_is_folded_to_a_count(checkout: Path, repo: FakeGit) -> None:
    for place in range(11):
        write(checkout, f"src/more{place:02}/order.py", "class Order:\n    total: int\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (
        about.status,
        "domains (13)" in about.out,
        about.out.endswith("    3 more domains\n"),
    ) == (
        0,
        True,
        True,
    )


def test_a_term_with_no_home_is_one_line_and_status_zero(checkout: Path, repo: FakeGit) -> None:
    about = fgraph(["about", "invoice", "--domains"], checkout, repo)
    assert (about.status, about.out) == (0, "no domain of src/ holds a home of the term invoice\n")


def test_about_with_no_flag_prints_its_model_and_no_domains(checkout: Path, repo: FakeGit) -> None:
    about = fgraph(["about", "order"], checkout, repo)
    assert (about.status, "  model (2)\n" in about.out, "  domains" in about.out) == (
        0,
        True,
        False,
    )


def test_an_id_that_is_no_term_is_refused_with_status_two(checkout: Path, repo: FakeGit) -> None:
    assert fgraph(["about", "S-0001", "--domains"], checkout, repo).status == 2


def test_a_name_the_record_holds_no_term_of_is_refused_with_status_two(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(["about", "nothing", "--domains"], checkout, repo).status == 2


def test_through_beside_domains_is_refused_with_status_two(checkout: Path, repo: FakeGit) -> None:
    assert fgraph(["about", "order", "--through", "--domains"], checkout, repo).status == 2


def test_several_ids_beside_domains_are_refused_with_status_two(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(["about", "order", "invoice", "--domains"], checkout, repo).status == 2


def test_a_record_in_no_git_work_tree_is_refused_with_status_two(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph_on_fake(["about", "order", "--domains"], checkout, repo, open_git=lambda _: None)
    assert about.status == 2


def test_the_json_holds_the_same_listing(checkout: Path, repo: FakeGit) -> None:
    about = fgraph(["about", "order", "--domains", "--format", "json"], checkout, repo)
    document = json.loads(about.out)
    assert [each["path"] for each in document["domains"]] == ["src/billing", "src/shipping"]
