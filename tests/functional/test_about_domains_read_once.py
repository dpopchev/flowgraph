"""The invariants of U-0148: one run of fgraph about TERM --domains parses each file of the regions
at most once, builds the map of the terms once, and parses no file for a term with no home.

The shell is called with a parse that counts, on a record and the fake of the port of git; no git
process is started. The files are an order and an invoice in two domains.
"""

import ast
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from flowgraph.about import domains_relations, domains_said
from flowgraph.output_format import OutputFormat
from flowgraph.store.store import open_files
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

FILES = {
    "src/sales/order.py": (
        "from dataclasses import dataclass\n\n\n"
        "@dataclass\nclass Order:\n    id: str\n    total: int\n\n\n"
        "class PaidOrder(Order): ...\n\n\n"
        "def paid(order: Order) -> PaidOrder:\n    return PaidOrder(order.id, order.total)\n"
    ),
    "src/billing/order.py": "class Order:\n    id: str\n    total: int\n    due: str\n",
    "src/billing/invoice.py": (
        "from src.sales.order import Order\n\n\n"
        "class Invoice:\n    id: str\n    total: int\n\n\n"
        "def bill(order: Order) -> Invoice:\n    return Invoice(order.id, order.total)\n"
    ),
}


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A record with the terms order, invoice and customer, and the files of FILES in src/."""
    path = repo.checkout
    for term in ("order", "invoice", "customer"):
        assert fgraph(["add", "term", term, "--means", f"the {term}"], path, repo).status == 0
    for name, text in FILES.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text, encoding="utf-8")
    return path


class Counting:
    """A parse that counts what it parses, each text of FILES by the text."""

    def __init__(self) -> None:
        self.count: Counter[str] = Counter()

    def __call__(self, source: str) -> ast.Module:
        self.count[source] += 1
        return ast.parse(source)


def said(term: str, checkout: Path, repo: FakeGit, parse: Counting, format_: str) -> str:
    """What fgraph about TERM --domains says in the format, its files parsed through parse."""
    record = checkout / ".fgraph"
    return domains_said.domains_said(
        term, open_files(record), repo.open_git, record, format_, parse=parse
    ).out


@pytest.mark.parametrize("format_", [OutputFormat.TEXT, OutputFormat.JSON])
def test_each_file_of_the_regions_is_parsed_at_most_once_in_a_run(
    checkout: Path, repo: FakeGit, format_: str
) -> None:
    parse = Counting()
    assert "src/billing" in said("order", checkout, repo, parse, format_)
    assert set(parse.count) <= set(FILES.values())
    assert max(parse.count.values()) == 1


def test_the_map_of_the_terms_is_built_once_in_a_run(
    checkout: Path, repo: FakeGit, monkeypatch: pytest.MonkeyPatch
) -> None:
    built: list[str] = []

    def counted(name: str, real: Any) -> Any:
        def world_of(*args: Any) -> Any:
            built.append(name)
            return real(*args)

        return world_of

    monkeypatch.setattr(domains_said, "world_of", counted("said", domains_said.world_of))
    monkeypatch.setattr(
        domains_relations, "world_of", counted("relations", domains_relations.world_of)
    )
    record = checkout / ".fgraph"
    got = domains_said.domains_said("order", open_files(record), repo.open_git, record)
    assert "src/billing" in got.out
    assert built == ["said"]


@pytest.mark.parametrize("format_", [OutputFormat.TEXT, OutputFormat.JSON])
def test_a_term_with_no_home_is_answered_with_no_file_parsed(
    checkout: Path, repo: FakeGit, format_: str
) -> None:
    parse = Counting()
    assert "customer" in said("customer", checkout, repo, parse, format_)
    assert not parse.count
