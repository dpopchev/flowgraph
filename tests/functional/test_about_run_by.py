"""The criterion of S-0393: fgraph about TERM --domains lists the moves under states, each with the
commands that run it.

Run end to end on a record and the packages shipping, desk and billing in a temporary directory and
the fake of the port of git, tests/functional/fake_git.py; no git process is started.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

SHIPPING = (
    "class Base: ...\n"
    "class Order(Base):\n    total: int\n"
    "class PackedOrder(Base):\n    total: int\n"
    "class SentOrder(Base):\n    total: int\n"
    "def packed(order: Order) -> PackedOrder: ...\n"
    "def sent(order: PackedOrder) -> SentOrder: ...\n"
    "def pack_order(id: str) -> None:\n    made = packed(id)\n    print(made)\n"
    "def checked(id: str) -> None:\n    packed(id)\n"
    "def rebuilt(raw: str) -> PackedOrder:\n    return packed(raw)\n"
    "def _quietly(id: str) -> None:\n    made = packed(id)\n    print(made)\n"
)
DESK = "from shipping.order import sent\ndef send_parcel(id: str) -> str:\n    return sent(id)\n"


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
    """The given of S-0393: the packages shipping, desk and billing, the terms order and invoice."""
    path = repo.checkout
    for name, means in (("order", "what is bought"), ("invoice", "what is billed")):
        assert fgraph(["add", "term", name, "--means", means], path, repo).status == 0
    write(path, "src/shipping/order.py", SHIPPING)
    write(path, "src/desk/desk.py", DESK)
    write(path, "src/billing/invoice.py", "class Invoice:\n    total: int\n")
    return path


def test_states_names_each_move_with_the_commands_that_run_it(
    shipping: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], shipping, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what is bought\n"
        "  domains (1)\n"
        "    src/shipping\n"
        "      home  src/shipping/order.py\n"
        "        Order(Base)\n"
        "          total: int\n"
        "      states\n"
        "        packed  Order -> PackedOrder\n"
        "          run by  pack_order  src/shipping\n"
        "        sent  PackedOrder -> SentOrder\n"
        "          run by  send_parcel  src/desk\n"
        "      relates to no other term\n",
    )


def test_a_function_that_returns_a_state_of_the_term_and_a_private_one_are_no_commands(
    shipping: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], shipping, repo).out
    assert ("pack_order" in out, "rebuilt" in out, "_quietly" in out) == (True, False, False)


def test_a_function_that_throws_the_value_of_the_move_away_is_no_command(
    shipping: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], shipping, repo).out
    assert "checked" not in out


def test_a_move_no_public_function_calls_has_no_run_by_line(shipping: Path, repo: FakeGit) -> None:
    write(shipping, "src/desk/desk.py", "")
    out = fgraph(["about", "order", "--domains"], shipping, repo).out
    assert "        sent  PackedOrder -> SentOrder\n      relates" in out


def test_a_term_with_one_type_and_no_move_says_no_other_state(
    shipping: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "invoice", "--domains"], shipping, repo).out
    assert "      no other state\n" in out


def test_past_three_commands_the_rest_of_a_move_is_one_line_with_the_count(
    shipping: Path, repo: FakeGit
) -> None:
    more = "".join(
        f"def pack_{n}(id: str) -> None:\n    made = packed(id)\n    print(made)\n"
        for n in range(4)
    )
    write(shipping, "src/shipping/order.py", SHIPPING + more)
    out = fgraph(["about", "order", "--domains"], shipping, repo).out
    assert out.count("          run by  ") == 3 + 1
    assert "          2 more commands\n" in out


def test_the_json_holds_the_name_and_the_domain_of_each_command_of_a_move(
    shipping: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains", "--format", "json"], shipping, repo)
    moves = json.loads(about.out)["domains"][0]["actions"]["moves"]["actions"]
    assert [(each["name"], each["run_by"]) for each in moves] == [
        ("packed", [{"name": "pack_order", "domain": "src/shipping"}]),
        ("sent", [{"name": "send_parcel", "domain": "src/desk"}]),
    ]
