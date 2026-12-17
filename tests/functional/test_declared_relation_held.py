"""The criterion of S-0345: a declared relation follows a rename of any of its three terms and
holds back the removal of each, and the category relation is kept while it stands.

Run end to end in process on a record in a temporary directory: order paid-by customer, paid-by
a term of the category relation.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

SCRIPT = (
    ("add", "term", "order", "--means", "a purchase"),
    ("add", "term", "customer", "--means", "the one who buys"),
    ("add", "term", "paid-by", "--means", "the one who pays for it"),
    ("amend", "paid-by", "--category", "relation"),
    ("relate", "order", "paid-by", "customer"),
)
RELATE = ("relate", "order", "paid-by", "customer")
STANDS = (
    "order paid-by customer stands, taken back with fgraph relate order paid-by customer --remove"
)


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def relation_lines(record: Path, name: str) -> list[str]:
    """The lines of fgraph about of the term that print a declared relation."""
    out = run(record, "about", name)
    return [line for line in out.splitlines() if line.startswith("  relation  ")]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """The record with order paid-by customer."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


@pytest.mark.parametrize(
    ("old", "new", "read", "line"),
    [
        ("order", "sale", "sale", "  relation  sale paid-by customer"),
        ("customer", "buyer", "order", "  relation  order paid-by buyer"),
        ("paid-by", "billed-to", "order", "  relation  order billed-to customer"),
    ],
    ids=["the-first", "the-second", "the-relation"],
)
def test_a_rename_of_each_of_the_three_carries_it(
    record: Path, old: str, new: str, read: str, line: str
) -> None:
    run(record, "amend", old, "--name", new)
    assert relation_lines(record, read) == [line]


def test_a_rename_carries_a_relation_of_a_term_to_itself(record: Path) -> None:
    run(record, "relate", "order", "paid-by", "order")
    run(record, "amend", "order", "--name", "sale")
    assert relation_lines(record, "sale") == [
        "  relation  sale paid-by customer",
        "  relation  sale paid-by sale",
    ]


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_the_removal_of_each_of_the_three_is_refused_while_it_stands(
    record: Path, name: str
) -> None:
    outcome = fgraph(["remove", name, "--reason", "not needed"], record)
    assert last_error(outcome) == (2, f"fgraph: error: {name} cannot be removed: {STANDS}")


@pytest.mark.parametrize("name", ["order", "customer", "paid-by"])
def test_each_of_the_three_is_removed_once_it_is_taken_back(record: Path, name: str) -> None:
    run(record, *RELATE, "--remove")
    assert run(record, "remove", name, "--reason", "not needed") == f"removed {name}\n"


@pytest.mark.parametrize("word", ["none", "actor"])
def test_the_category_relation_is_kept_while_it_stands(record: Path, word: str) -> None:
    outcome = fgraph(["amend", "paid-by", "--category", word], record)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: paid-by keeps the category relation: {STANDS}",
    )


def test_the_category_relation_is_taken_back_once_nothing_is_related_by_it(record: Path) -> None:
    run(record, *RELATE, "--remove")
    assert run(record, "amend", "paid-by", "--category", "none") == (
        "took back the category of paid-by\n"
    )


@pytest.mark.parametrize("kind", ["is-a", "part-of"])
def test_is_a_and_part_of_cannot_take_the_category_relation(record: Path, kind: str) -> None:
    run(record, "add", "term", kind, "--means", "a word fgraph keeps")
    outcome = fgraph(["amend", kind, "--category", "relation"], record)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: {kind} cannot take the category relation: fgraph keeps {kind} itself",
    )


@pytest.mark.parametrize(
    ("held", "named"),
    [('"customer"', '"nobody"'), ("paid-by =", "owns =")],
    ids=["its-end", "its-name"],
)
def test_a_relation_written_by_hand_to_no_term_is_refused_naming_its_file(
    record: Path, held: str, named: str
) -> None:
    path = record / ".fgraph" / "terms" / "order.toml"
    path.write_text(path.read_text("utf-8").replace(held, named), "utf-8")
    word = named.strip('"= ')
    assert last_error(fgraph(["terms"], record)) == (
        2,
        f"fgraph: error: {path}: relation names {word}, which is not in the record",
    )


def test_a_loop_of_declared_relations_is_read(record: Path) -> None:
    run(record, "relate", "customer", "paid-by", "order")
    run(record, "relate", "order", "paid-by", "order")
    assert fgraph(["terms"], record).status == 0
