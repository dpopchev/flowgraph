"""The criterion of S-0345: a term of the category relation is never renamed is-a or part-of,
the two kinds fgraph keeps, so a declared relation can always be taken back by its name.

Run end to end in process on a record in a temporary directory: order, customer and paid-by, a
term of the category relation.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, files_of

pytestmark = pytest.mark.functional

SCRIPT = (
    ("add", "term", "order", "--means", "a purchase"),
    ("add", "term", "customer", "--means", "the one who buys"),
    ("add", "term", "paid-by", "--means", "the one who pays for it"),
    ("amend", "paid-by", "--category", "relation"),
)
RELATE = ("relate", "order", "paid-by", "customer")


def run(record: Path, *argv: str) -> str:
    """The output of the command, asserted to exit 0."""
    outcome = fgraph([*argv], record)
    assert outcome.status == 0, outcome.err
    return outcome.out


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """The record with paid-by of the category relation and no relation by it."""
    for argv in SCRIPT:
        run(tmp_path, *argv)
    return tmp_path


@pytest.fixture
def record(plain: Path) -> Path:
    """The record with order paid-by customer."""
    run(plain, *RELATE)
    return plain


@pytest.mark.parametrize("kind", ["is-a", "part-of"])
@pytest.mark.parametrize("held", ["standing", "none"])
def test_a_rename_of_a_term_of_the_category_relation_to_a_kind_is_refused(
    plain: Path, kind: str, held: str
) -> None:
    if held == "standing":
        run(plain, *RELATE)
    outcome = fgraph(["amend", "paid-by", "--name", kind], plain)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: {kind} cannot take the category relation: fgraph keeps {kind} itself",
    )


@pytest.mark.parametrize("kind", ["is-a", "part-of"])
def test_a_rename_refused_changes_no_file(record: Path, kind: str) -> None:
    before = files_of(record)
    fgraph(["amend", "paid-by", "--name", kind], record)
    assert files_of(record) == before


@pytest.mark.parametrize("category", ["none", "actor"], ids=["no-category", "another-category"])
@pytest.mark.parametrize("kind", ["is-a", "part-of"])
def test_a_term_not_of_the_category_relation_is_renamed_as_before(
    plain: Path, category: str, kind: str
) -> None:
    run(plain, "add", "term", "word", "--means", "a word")
    if category != "none":
        run(plain, "amend", "word", "--category", category)
    assert run(plain, "amend", "word", "--name", kind) == f"renamed word to {kind}\n"
