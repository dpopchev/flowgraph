"""The criterion of S-0402, fgraph shortfall --since REF: a package added under a path of
about.exclude since REF is no new gap.

Run end to end on the fake of the port of git: main holds the terms order and invoice with their
packages; the work tree then adds the package plumbing, named after no term, uncommitted.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.functional.land_setup import fgraph

pytestmark = pytest.mark.functional

PLUMBING = "src/shop/plumbing/helpers.py"
NEW_PACKAGE = "package-no-term (1)\n  plumbing\n"


def put(top: Path, name: str, text: str) -> None:
    """Write the file of the name under top, its folders made."""
    (top / name).parent.mkdir(parents=True, exist_ok=True)
    (top / name).write_text(text, encoding="utf-8")


def since(repo: FakeGit) -> Outcome:
    """The run of fgraph shortfall --since main in the checkout."""
    return fgraph(["shortfall", "--since", "main"], repo.checkout, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository whose main holds the terms order and invoice and a package of each."""
    held = FakeGit(tmp_path / "project")
    top = held.checkout
    (top / ".fgraph").mkdir()
    for name in ("order", "invoice"):
        fgraph(["add", "term", name, "--means", f"a {name}"], top, held)
        put(top, f"src/shop/{name}/{name}.py", f"class {name.title()}:\n    id: str\n")
    held.commit_all(top, "chore: main")
    return held


def test_a_package_added_under_no_excluded_path_is_the_one_new_gap(repo: FakeGit) -> None:
    put(repo.checkout, PLUMBING, "x = 1\n")
    shown = since(repo)
    assert (shown.status, shown.out.endswith(NEW_PACKAGE)) == (1, True)


def test_a_package_added_under_an_excluded_path_is_no_new_gap_and_the_exit_is_zero(
    repo: FakeGit,
) -> None:
    put(repo.checkout, PLUMBING, "x = 1\n")
    fgraph(["config", "set", "about.exclude", "src/shop/plumbing"], repo.checkout, repo)
    shown = since(repo)
    assert (shown.status, shown.out) == (0, "no new gap since main\n")
