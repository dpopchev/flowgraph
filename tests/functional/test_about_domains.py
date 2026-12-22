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
        "      no change of state\n"
        "      relates to no other term\n"
        "    src/shipping\n"
        "      home  src/shipping/order.py\n"
        "        Order\n"
        "          address: str\n"
        "          total: int\n"
        "      no change of state\n"
        "      relates to no other term\n"
        "  Order has 2 shapes: in src/billing and in src/shipping\n",
    )


def test_past_ten_domains_the_rest_is_folded_to_a_count(checkout: Path, repo: FakeGit) -> None:
    for place in range(11):
        write(checkout, f"src/more{place:02}/order.py", "class Order:\n    total: int\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (
        about.status,
        "domains (13)" in about.out,
        "    3 more domains\n" in about.out,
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


TYPE = ["add", "term", "type", "--means", "a kind of thing"]
LEDGER = ["add", "term", "ledger", "--means", "the book of accounts"]
PACKAGES = ("billing", "shipping", "stock", "tax", "users")


@pytest.fixture
def shop(repo: FakeGit) -> Path:
    """The criterion of S-0392: the top package shop, five packages, four with a module types,
    a loose module ledger, and the terms order, type and ledger."""
    path = repo.checkout
    for argv in (ORDER, TYPE, LEDGER):
        assert fgraph(argv, path, repo).status == 0
    write(path, "src/shop/billing/order.py", "class Order:\n    total: int\n")
    write(
        path, "src/shop/shipping/order.py", "class Label: ...\nclass Parcel: ...\ndef ship(): ...\n"
    )
    write(path, "src/shop/ledger.py", "class Ledger:\n    lines: int\n")
    for each in PACKAGES:
        write(path, f"src/shop/{each}/main.py", "x = 1\n")
    for each in PACKAGES[:4]:
        write(path, f"src/shop/{each}/types.py", "class Other: ...\n")
    return path


def test_a_home_with_no_class_named_after_the_term_lists_the_classes_it_defines(
    shop: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], shop, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer buys\n"
        "  domains (2)\n"
        "    src/shop/billing\n"
        "      home  src/shop/billing/order.py\n"
        "        Order\n"
        "          total: int\n"
        "      no change of state\n"
        "      relates to no other term\n"
        "    src/shop/shipping\n"
        "      home  src/shop/shipping/order.py\n"
        "        no class named order\n"
        "        defines  Label, Parcel\n",
    )


def test_past_ten_classes_it_defines_the_rest_is_one_line_with_the_count(
    shop: Path, repo: FakeGit
) -> None:
    write(shop, "src/shop/shipping/order.py", "".join(f"class C{n:02}: ...\n" for n in range(13)))
    about = fgraph(["about", "order", "--domains"], shop, repo)
    assert about.out.endswith(
        "        defines  C00, C01, C02, C03, C04, C05, C06, C07, C08, C09\n"
        "        3 more classes\n"
    )


def test_a_name_most_packages_hold_as_a_file_with_no_class_is_left_out_as_a_role_in_one_line(
    shop: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "type", "--domains"], shop, repo)
    assert (about.status, about.out) == (
        0,
        "type\n"
        "  means  a kind of thing\n"
        "  type is a file in 4 of the 5 packages with no class named after it in any: "
        "read as a role of a package and left out\n",
    )


def test_a_role_where_one_package_holds_a_class_lists_it_and_counts_the_others(
    shop: Path, repo: FakeGit
) -> None:
    write(shop, "src/shop/tax/types.py", "class Type:\n    id: int\n")
    about = fgraph(["about", "type", "--domains"], shop, repo)
    assert (about.status, "  domains (1)\n    src/shop/tax\n" in about.out) == (0, True)
    assert about.out.endswith(
        "    3 more domains hold type as a file with no class named after it:"
        " read as a role of a package and left out\n"
    )


def test_a_loose_module_of_the_top_package_is_its_own_domain_by_the_path_of_its_file(
    shop: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "ledger", "--domains"], shop, repo)
    assert (about.status, about.out) == (
        0,
        "ledger\n"
        "  means  the book of accounts\n"
        "  domains (1)\n"
        "    src/shop/ledger.py\n"
        "      home  src/shop/ledger.py\n"
        "        Ledger\n"
        "          lines: int\n"
        "      no change of state\n"
        "      relates to no other term\n",
    )


def test_a_home_that_is_not_valid_python_is_listed_with_no_class_and_one_warning(
    shop: Path, repo: FakeGit
) -> None:
    write(shop, "src/shop/shipping/order.py", "class Order(:\n")
    about = fgraph(["about", "order", "--domains"], shop, repo)
    assert (about.status, "        no class named order\n" in about.out, about.err) == (
        0,
        True,
        "fgraph: warning: src/shop/shipping/order.py is not valid Python: "
        "left out of the domains of order\n",
    )


PARCEL = ["add", "term", "parcel", "--means", "what is sent back"]


def test_a_name_with_two_shapes_and_a_shape_held_under_another_name_are_each_one_shapes_line(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(PARCEL, checkout, repo).status == 0
    write(checkout, "src/returns/parcel.py", "class Parcel:\n    address: str\n    total: int\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, about.out.splitlines()[-2:]) == (
        0,
        [
            "  Order has 2 shapes: in src/billing and in src/shipping",
            "  the shape of Order in src/shipping is that of Parcel in src/returns",
        ],
    )


def test_the_other_name_says_its_shape_is_that_of_the_class_of_the_other_domain(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(PARCEL, checkout, repo).status == 0
    write(checkout, "src/returns/parcel.py", "class Parcel:\n    address: str\n    total: int\n")
    about = fgraph(["about", "parcel", "--domains"], checkout, repo)
    assert (
        about.status,
        about.out.endswith(
            "  the shape of Parcel in src/returns is that of Order in src/shipping\n"
        ),
    ) == (0, True)


def test_domains_that_agree_and_a_shape_no_other_name_holds_print_no_shapes_line(
    checkout: Path, repo: FakeGit
) -> None:
    write(checkout, "src/billing/order.py", "class Order:\n    address: str\n    total: int\n")
    about = fgraph(["about", "order", "--domains"], checkout, repo)
    assert (about.status, "shape" in about.out) == (0, False)


def test_a_class_with_no_field_is_never_listed_as_sharing_a_shape(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(PARCEL, checkout, repo).status == 0
    write(checkout, "src/billing/order.py", "class Order:\n    pass\n")
    write(checkout, "src/returns/parcel.py", "class Parcel:\n    pass\n")
    about = fgraph(["about", "parcel", "--domains"], checkout, repo)
    assert (about.status, "shape of" in about.out) == (0, False)


def test_the_json_holds_the_shapes_the_domains_differ_in_and_the_classes_that_share_one(
    checkout: Path, repo: FakeGit
) -> None:
    assert fgraph(PARCEL, checkout, repo).status == 0
    write(checkout, "src/returns/parcel.py", "class Parcel:\n    address: str\n    total: int\n")
    about = fgraph(["about", "order", "--domains", "--format", "json"], checkout, repo)
    assert json.loads(about.out)["shapes"] == {
        "differ": [["src/billing"], ["src/shipping"]],
        "shared": [
            {
                "domain": "src/shipping",
                "name": "Order",
                "other_domain": "src/returns",
                "other_name": "Parcel",
            }
        ],
        "shared_folded": 0,
    }


PACKING = (
    "class Base: ...\n"
    "class Order(Base):\n    total: int\n"
    "class PackedOrder(Base):\n    total: int\n"
    "class SentOrder(Base):\n    total: int\n"
    "def packed(order: Order) -> PackedOrder: ...\n"
    "def sent(order: PackedOrder) -> SentOrder: ...\n"
    "def make_order(total: str) -> Order: ...\n"
    "def renamed(order: Order, name: str) -> Order: ...\n"
    "def _hidden(order: Order) -> PackedOrder: ...\n"
)


@pytest.fixture
def packing(repo: FakeGit) -> Path:
    """The criterion of S-0389: the package shipping with Order, PackedOrder and SentOrder of one
    base and its functions, the package billing with one Invoice, and the terms order, invoice."""
    path = repo.checkout
    for argv in (ORDER, INVOICE):
        assert fgraph(argv, path, repo).status == 0
    write(path, "src/shipping/order.py", PACKING)
    write(path, "src/billing/invoice.py", "class Invoice:\n    total: int\n")
    return path


def test_changes_state_names_each_move_with_its_types_and_updates_names_the_rest(
    packing: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains"], packing, repo)
    assert (about.status, about.out) == (
        0,
        "order\n"
        "  means  what a customer buys\n"
        "  domains (1)\n"
        "    src/shipping\n"
        "      home  src/shipping/order.py\n"
        "        Order(Base)\n"
        "          total: int\n"
        "      changes state\n"
        "        packed  Order -> PackedOrder\n"
        "        sent  PackedOrder -> SentOrder\n"
        "      updates\n"
        "        renamed  Order\n"
        "      relates to no other term\n",
    )


def test_a_function_that_takes_no_type_of_the_domain_is_in_neither_changes_state_nor_updates(
    packing: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], packing, repo).out
    assert ("packed  Order" in out, "make_order" in out) == (True, False)


def test_a_private_function_is_not_listed_among_the_changes_state(
    packing: Path, repo: FakeGit
) -> None:
    out = fgraph(["about", "order", "--domains"], packing, repo).out
    assert ("packed  Order" in out, "_hidden" in out) == (True, False)


def test_a_domain_with_one_type_and_no_changes_state_function_says_no_change_of_state(
    packing: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "invoice", "--domains"], packing, repo)
    assert (about.status, about.out) == (
        0,
        "invoice\n"
        "  means  what is billed\n"
        "  domains (1)\n"
        "    src/billing\n"
        "      home  src/billing/invoice.py\n"
        "        Invoice\n"
        "          total: int\n"
        "      no change of state\n"
        "      relates to no other term\n",
    )


def test_past_ten_changes_state_functions_the_rest_is_one_line_with_the_count(
    packing: Path, repo: FakeGit
) -> None:
    more = "".join(f"def step{n:02}(order: Order) -> PackedOrder: ...\n" for n in range(11))
    write(packing, "src/shipping/order.py", PACKING + more)
    about = fgraph(["about", "order", "--domains"], packing, repo)
    assert "        3 more changes of state\n" in about.out


def test_the_json_holds_the_changes_state_and_the_updates_of_each_domain(
    packing: Path, repo: FakeGit
) -> None:
    about = fgraph(["about", "order", "--domains", "--format", "json"], packing, repo)
    actions = json.loads(about.out)["domains"][0]["actions"]
    assert (
        [each["name"] for each in actions["moves"]["actions"]],
        [each["name"] for each in actions["updates"]["actions"]],
    ) == (["packed", "sent"], ["renamed"])
