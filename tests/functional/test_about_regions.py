"""The criterion of S-0391, its first slice: fgraph about TERM --domains reads the regions the
configuration lists as it reads the source folder.

Run end to end on a record and a repository with no source folder and the fake of the port of git,
tests/functional/fake_git.py; no git process is started.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

SEARCH = ["add", "term", "search", "--means", "the walk over candidates"]
VALIDITY = ["add", "term", "validity", "--means", "whether a result may be trusted"]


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
    """A record with the terms search and validity, and a folder lib holding a Python package
    mathlib with a module search; no source folder."""
    path = repo.checkout
    for argv in (SEARCH, VALIDITY):
        assert fgraph(argv, path, repo).status == 0
    write(path, "lib/mathlib/search.py", "class Search:\n    query: str\n    depth: int\n")
    write(path, "lib/mathlib/other.py", "class Probe: ...\n")
    write(path, "lib/mathlib/10_search/steps.py", "class Step:\n    name: str\n")
    return path


def test_with_the_regions_set_to_lib_the_module_and_the_numbered_folder_are_two_domains(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "search\n"
        "  means  the walk over candidates\n"
        "  domains (2)\n"
        "    lib/mathlib/10_search\n"
        "      home  lib/mathlib/10_search/\n"
        "        no class named search\n"
        "        defines  Step\n"
        "    lib/mathlib/search.py\n"
        "      home  lib/mathlib/search.py\n"
        "        Search\n"
        "          query: str\n"
        "          depth: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_a_folder_that_is_no_region_is_not_read(checkout: Path, repo: FakeGit) -> None:
    write(checkout, "tools/search.py", "class Search:\n    other: int\n")
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert "tools/" not in about.out


def test_two_regions_are_both_read(checkout: Path, repo: FakeGit) -> None:
    write(checkout, "tools/kit/search.py", "class Search:\n    other: int\n")
    assert fgraph(["config", "set", "about.regions", "lib, tools"], checkout, repo).status == 0
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert "domains (3)" in about.out


def test_a_file_git_does_not_track_in_a_region_is_in_no_listing(
    checkout: Path, repo: FakeGit
) -> None:
    repo.ignore("build")
    write(checkout, "lib/mathlib/build/search.py", "class Search:\n    built: int\n")
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert (about.status, "build" in about.out) == (0, False)


def test_with_the_key_not_set_the_source_folder_is_the_one_region(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "src/shop/search.py", "class Search:\n    query: str\n")
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert "    src/shop/search.py\n" in about.out
    assert "lib/" not in about.out


def test_a_repository_with_no_source_folder_and_no_key_says_it_holds_no_region(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "search", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "no region: no file in src/ (about.regions lists the regions)\n",
    )


def test_the_states_and_the_commands_of_a_module_of_a_region_are_read_as_under_src(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(["add", "term", "order", "--means", "what is bought"], path, repo).status == 0
    write(
        path,
        "lib/shipping/order.py",
        "class Base: ...\n"
        "class Order(Base):\n    total: int\n"
        "class PackedOrder(Base):\n    total: int\n"
        "def packed(order: Order) -> PackedOrder: ...\n"
        "def pack_order(id: str) -> None:\n    made = packed(id)\n    print(made)\n",
    )
    write(path, "lib/desk/desk.py", "from shipping.order import packed\nx = 1\n")
    assert fgraph(["config", "set", "about.regions", "lib"], path, repo).status == 0
    about = fgraph(["about", "order", "--domains"], path, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what is bought\n"
        "  domains (1)\n"
        "    lib/shipping\n"
        "      home  lib/shipping/order.py\n"
        "        Order(Base)\n"
        "          total: int\n"
        "      states\n"
        "        packed  Order -> PackedOrder\n"
        "          run by  pack_order  lib/shipping\n"
        "      relates to no other term\n",
    )
