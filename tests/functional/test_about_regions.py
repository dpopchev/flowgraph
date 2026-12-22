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

ORDER = ["add", "term", "order", "--means", "what a customer asks for"]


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
    """A record with the term order, and a folder lib holding a Python package shop with a module
    order; no source folder."""
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(path, "lib/shop/order.py", "class Order:\n    id: str\n    total: int\n")
    write(path, "lib/shop/other.py", "class Other: ...\n")
    write(path, "lib/shop/10_order/steps.py", "class Step:\n    name: str\n")
    return path


def test_with_the_regions_set_to_lib_the_module_and_the_numbered_folder_are_two_domains(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer asks for\n"
        "  domains (2)\n"
        "    lib/shop/10_order\n"
        "      home  lib/shop/10_order/\n"
        "        no class named order\n"
        "        defines  Step\n"
        "    lib/shop/order.py\n"
        "      home  lib/shop/order.py\n"
        "        Order\n"
        "          id: str\n"
        "          total: int\n"
        "      no other state\n"
        "      relates to no other term\n",
    )


def test_a_folder_that_is_no_region_is_not_read(checkout: Path, repo: FakeGit) -> None:
    write(checkout, "tools/order.py", "class Order:\n    other: int\n")
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert "tools/" not in about.out


def test_two_regions_are_both_read(checkout: Path, repo: FakeGit) -> None:
    write(checkout, "tools/billing/order.py", "class Order:\n    other: int\n")
    assert fgraph(["config", "set", "about.regions", "lib, tools"], checkout, repo).status == 0
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert "domains (3)" in about.out


def test_a_file_git_does_not_track_in_a_region_is_in_no_listing(
    checkout: Path, repo: FakeGit
) -> None:
    repo.ignore("build")
    write(checkout, "lib/shop/build/order.py", "class Order:\n    built: int\n")
    assert fgraph(["config", "set", "about.regions", "lib"], checkout, repo).status == 0
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, "build" in about.out) == (0, False)


def test_with_the_key_not_set_the_source_folder_is_the_one_region(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "src/shop/order.py", "class Order:\n    id: str\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert "    src/shop/order.py\n" in about.out
    assert "lib/" not in about.out


def test_a_repository_with_no_source_folder_and_no_key_says_it_holds_no_region(
    checkout: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out) == (
        0,
        "no region: no file in src/ (about.regions lists the regions)\n",
    )


def test_the_states_and_the_commands_of_a_module_of_a_region_are_read_as_under_src(
    repo: FakeGit,
) -> None:
    path = repo.checkout
    assert fgraph(ORDER, path, repo).status == 0
    write(
        path,
        "lib/shop/order.py",
        "class Base: ...\n"
        "class Order(Base):\n    id: str\n    total: int\n"
        "class PackedOrder(Base):\n    total: int\n"
        "def packed(order: Order) -> PackedOrder: ...\n"
        "def pack_order(id: str) -> None:\n    made = packed(id)\n    print(made)\n",
    )
    write(path, "tools/billing/invoice.py", "from shop.order import packed\nx = 1\n")
    assert fgraph(["config", "set", "about.regions", "lib, tools"], path, repo).status == 0
    about = fgraph(["about", "order", "--domains"], path, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer asks for\n"
        "  domains (1)\n"
        "    lib/shop/order.py\n"
        "      home  lib/shop/order.py\n"
        "        Order(Base)\n"
        "          id: str\n"
        "          total: int\n"
        "      states\n"
        "        packed  Order -> PackedOrder\n"
        "          run by  pack_order  lib/shop\n"
        "      relates to no other term\n",
    )
