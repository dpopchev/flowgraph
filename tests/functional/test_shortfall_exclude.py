"""The criterion of S-0402, fgraph shortfall leaves out the paths of about.exclude.

Run end to end on a record and a repository with the fake of the port of git: the package shop holds
the packages order and invoice, named after a term, and plumbing, named after none.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

PLUMBING = "src/shop/plumbing"
THREE = {
    "src/shop/order/order.py": "class Order:\n    id: str\n",
    "src/shop/invoice/invoice.py": "class Invoice:\n    id: str\n",
    "src/shop/plumbing/helpers.py": "def pad(text):\n    return text\n",
}


def fgraph(argv: list[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test: the terms order and invoice and the three packages of shop."""
    held = FakeGit(tmp_path / "project")
    for name in ("order", "invoice"):
        assert (
            fgraph(["add", "term", name, "--means", f"a {name}"], held.checkout, held).status == 0
        )
    for path, text in THREE.items():
        (held.checkout / path).parent.mkdir(parents=True, exist_ok=True)
        (held.checkout / path).write_text(text, encoding="utf-8")
    return held


def packages(shown: Outcome) -> str:
    """The lines of the kind package-no-term of the text of fgraph shortfall."""
    lines = shown.out.splitlines()
    start = next(number for number, line in enumerate(lines) if line.startswith("package-no-term"))
    return "\n".join(lines[start : start + 3])


def test_with_the_key_not_set_plumbing_is_listed_under_package_no_term(repo: FakeGit) -> None:
    assert packages(fgraph(["shortfall"], repo.checkout, repo)).startswith(
        "package-no-term (1)\n  plumbing"
    )


def test_with_the_key_set_to_the_package_it_is_listed_no_more_and_the_count_is_one_lower(
    repo: FakeGit,
) -> None:
    assert fgraph(["config", "set", "about.exclude", PLUMBING], repo.checkout, repo).status == 0
    assert packages(fgraph(["shortfall"], repo.checkout, repo)).startswith("package-no-term (0)")


def test_a_term_whose_only_module_is_under_an_excluded_path_is_listed_under_term_no_module(
    repo: FakeGit,
) -> None:
    fgraph(["config", "set", "about.exclude", "src/shop/invoice"], repo.checkout, repo)
    shown = fgraph(["shortfall"], repo.checkout, repo)
    assert "term-no-module (1)\n  invoice" in shown.out
