"""The criterion of S-0394: fgraph about TERM --domains names under a move the command that reaches
it through a private function or through another move, and no function that returns a state.

Run end to end on a record and the packages parcel, order, desk and cli in a temporary directory
and the fake of the port of git, tests/functional/fake_git.py; no git process is started.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

PARCEL = (
    "class Base: ...\n"
    "class Parcel(Base):\n    weight: int\n"
    "class SentParcel(Base):\n    weight: int\n"
    "def sent(parcel: Parcel) -> SentParcel: ...\n"
)
ORDER = (
    "from parcel.parcel import Parcel, sent\n"
    "class Base: ...\n"
    "class Order(Base):\n    total: int\n"
    "class ShippedOrder(Base):\n    total: int\n"
    "def shipped(order: Order) -> ShippedOrder:\n    made = sent(Parcel())\n    return made\n"
    "def ship_order(id: str) -> None:\n    made = shipped(id)\n    print(made)\n"
)
DESK = (
    "from parcel.parcel import SentParcel, sent\n"
    "def _dropped(id: str) -> str:\n    return sent(id)\n"
    "def drop_parcel(id: str) -> None:\n    made = _dropped(id)\n    print(made)\n"
    "def last_sent(id: str) -> SentParcel | None:\n    return sent(id)\n"
    "def was_sent(id: str) -> bool:\n    return sent(id) is not None\n"
)
CLI = (
    "from order.order import ship_order\n"
    "def main(argv: list[str]) -> int:\n    made = ship_order(argv[0])\n    return len(argv)\n"
)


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
def shipping(repo: FakeGit) -> Path:
    """The given of S-0394: the packages parcel, order, desk and cli, the terms parcel and order."""
    path = repo.checkout
    for name, means in (("parcel", "what is sent"), ("order", "what is bought")):
        assert fgraph(["add", "term", name, "--means", means], path, repo).status == 0
    for module, text in (
        ("parcel/parcel", PARCEL),
        ("order/order", ORDER),
        ("desk/desk", DESK),
        ("cli/cli", CLI),
    ):
        write(path, f"src/{module}.py", text)
    return path


def parcel_out(shipping: Path, repo: FakeGit) -> str:
    """What fgraph about parcel --domains prints."""
    return fgraph(["about", "parcel", "--domains"], shipping, repo).out


def test_a_command_that_reaches_the_move_through_a_private_function_is_named(
    shipping: Path, repo: FakeGit
) -> None:
    assert "          run by  drop_parcel  src/desk\n" in parcel_out(shipping, repo)


def test_a_command_that_reaches_the_move_through_a_move_of_another_term_is_named(
    shipping: Path, repo: FakeGit
) -> None:
    assert "          run by  ship_order  src/order\n" in parcel_out(shipping, repo)


def test_a_move_of_another_term_is_named_under_no_run_by_line(
    shipping: Path, repo: FakeGit
) -> None:
    assert "shipped  src" not in parcel_out(shipping, repo)


def test_a_function_that_returns_a_state_or_nothing_is_named_under_no_run_by_line(
    shipping: Path, repo: FakeGit
) -> None:
    assert "last_sent  src" not in parcel_out(shipping, repo)


def test_a_function_that_only_compares_what_the_move_returns_is_named_under_no_run_by_line(
    shipping: Path, repo: FakeGit
) -> None:
    assert "was_sent  src" not in parcel_out(shipping, repo)


def test_a_function_that_calls_a_command_is_named_under_no_run_by_line(
    shipping: Path, repo: FakeGit
) -> None:
    assert "main  src" not in parcel_out(shipping, repo)


def test_a_move_named_for_the_command_that_calls_it_is_as_it_was_printed(
    shipping: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], shipping, repo).out
    assert (
        "        shipped  Order -> ShippedOrder\n          run by  ship_order  src/order\n" in out
    )
