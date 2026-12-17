"""The criterion of S-0345: fgraph relate order paid-by customer ties two terms by a relation a
user declared, as a term of the category relation with its meaning.

Run end to end through `run` on real files in a temporary directory and the fake of the port of
git, tests/functional/fake_git.py, from which its commit is read; no git process is started
(F-0047#1).
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERMS = (
    ("add", "term", "order", "--means", "a purchase a customer makes"),
    ("add", "term", "customer", "--means", "the one who buys"),
    ("add", "term", "paid-by", "--means", "the one who pays for it"),
    ("add", "term", "paid", "--means", "settled"),
    ("add", "term", "buyer", "--means", "the one who orders"),
    ("add", "term", "gate", "--means", "a check before a landing"),
    ("amend", "paid-by", "--category", "relation"),
    ("amend", "buyer", "--category", "actor"),
)
RELATE = ["relate", "order", "paid-by", "customer"]
BRANCH = "wi/S-0001-the-title"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def term_file(checkout: Path, name: str) -> str:
    """The text of the file of the term of that name."""
    return (checkout / ".fgraph" / "terms" / f"{name}.toml").read_text(encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main whose record holds the terms of TERMS, paid-by of the category
    relation, buyer an actor, gate a term of the process and paid of no category."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(
        "[git]\ncommit = true\n[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "first")
    for argv in TERMS:
        assert fgraph(argv, path, repo).status == 0
    return path


def test_the_relation_is_written_and_said(checkout: Path, repo: FakeGit) -> None:
    outcome = fgraph(RELATE, checkout, repo)
    assert (
        outcome.status,
        outcome.out,
        term_file(checkout, "order").endswith('[relations]\npaid-by = [\n    "customer",\n]\n'),
    ) == (0, "related order paid-by customer\n", True)


def test_the_relate_commits_the_file_of_the_first_term_alone(checkout: Path, repo: FakeGit) -> None:
    fgraph(RELATE, checkout, repo)
    assert (
        repo.head(checkout).message,
        repo.changed_files(repo.head(checkout).sha),
    ) == ("fgraph: relate order in the record", [".fgraph/terms/order.toml"])


def test_the_remove_commits_the_file_of_the_first_term_alone(checkout: Path, repo: FakeGit) -> None:
    fgraph(RELATE, checkout, repo)
    fgraph([*RELATE, "--remove"], checkout, repo)
    assert (
        repo.head(checkout).message,
        repo.changed_files(repo.head(checkout).sha),
    ) == ("fgraph: unrelate order in the record", [".fgraph/terms/order.toml"])


def test_no_file_of_another_term_changes(checkout: Path, repo: FakeGit) -> None:
    before = {name: term_file(checkout, name) for name in ("customer", "paid-by", "paid")}
    fgraph(RELATE, checkout, repo)
    assert {name: term_file(checkout, name) for name in before} == before


def test_a_word_that_is_no_term_is_refused_naming_how_to_declare_it(
    checkout: Path, repo: FakeGit
) -> None:
    assert last_error(fgraph(["relate", "order", "owns", "customer"], checkout, repo)) == (
        2,
        "fgraph: error: 'owns' is no kind of relation: is-a, part-of or a term of the category "
        "relation, declared with fgraph add term owns --means TEXT, then fgraph amend owns "
        "--category relation",
    )


@pytest.mark.parametrize("word", ["paid", "buyer"], ids=["no-category", "another-category"])
def test_a_term_of_no_category_relation_is_refused_naming_how_to_give_it(
    checkout: Path, repo: FakeGit, word: str
) -> None:
    assert last_error(fgraph(["relate", "order", word, "customer"], checkout, repo)) == (
        2,
        f"fgraph: error: '{word}' is no term of the category relation: declare it with fgraph "
        f"amend {word} --category relation",
    )


def test_a_refusal_writes_nothing(checkout: Path, repo: FakeGit) -> None:
    before = term_file(checkout, "order")
    fgraph(["relate", "order", "paid", "customer"], checkout, repo)
    assert term_file(checkout, "order") == before


def test_a_relation_held_already_is_refused(checkout: Path, repo: FakeGit) -> None:
    fgraph(RELATE, checkout, repo)
    assert last_error(fgraph(RELATE, checkout, repo)) == (
        2,
        "fgraph: error: order paid-by customer is held already",
    )


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("gate", "customer"),
        ("customer", "gate"),
        ("buyer", "customer"),
        ("customer", "buyer"),
        ("paid", "customer"),
        ("customer", "paid"),
    ],
    ids=[
        "from-the-process",
        "to-the-process",
        "from-a-category",
        "to-a-category",
        "from-no-category",
        "to-no-category",
    ],
)
def test_either_end_may_be_any_term(checkout: Path, repo: FakeGit, first: str, second: str) -> None:
    outcome = fgraph(["relate", first, "paid-by", second], checkout, repo)
    assert (outcome.status, outcome.out) == (0, f"related {first} paid-by {second}\n")


def test_a_declared_relation_may_close_a_cycle(checkout: Path, repo: FakeGit) -> None:
    fgraph(RELATE, checkout, repo)
    outcome = fgraph(["relate", "customer", "paid-by", "order"], checkout, repo)
    assert (outcome.status, outcome.out) == (0, "related customer paid-by order\n")


def test_a_term_may_be_related_to_itself(checkout: Path, repo: FakeGit) -> None:
    outcome = fgraph(["relate", "order", "paid-by", "order"], checkout, repo)
    assert (outcome.status, outcome.out) == (0, "related order paid-by order\n")


def test_the_relation_is_taken_back_with_remove(checkout: Path, repo: FakeGit) -> None:
    before = term_file(checkout, "order")
    fgraph(RELATE, checkout, repo)
    outcome = fgraph([*RELATE, "--remove"], checkout, repo)
    assert (outcome.status, outcome.out, term_file(checkout, "order")) == (
        0,
        "unrelated order paid-by customer\n",
        before,
    )


def test_a_relation_not_held_taken_back_is_refused(checkout: Path, repo: FakeGit) -> None:
    assert last_error(fgraph([*RELATE, "--remove"], checkout, repo)) == (
        2,
        "fgraph: error: order is not paid-by customer",
    )


@pytest.mark.parametrize("kind", ["is-a", "part-of"])
def test_is_a_and_part_of_keep_their_rule_on_loops(
    checkout: Path, repo: FakeGit, kind: str
) -> None:
    fgraph(["relate", "order", kind, "customer"], checkout, repo)
    assert last_error(fgraph(["relate", "customer", kind, "order"], checkout, repo)) == (
        2,
        f"fgraph: error: customer {kind} order would close a cycle: order is {kind} customer",
    )


def test_a_branch_of_a_work_item_refuses_it(checkout: Path, repo: FakeGit, tmp_path: Path) -> None:
    fgraph(["add", "story", "the title", *CRITERION], checkout, repo)
    task = ["add", "task", "a task", "--parent", "S-0001", "--output", "o", "--check", "make"]
    fgraph(task, checkout, repo)
    fgraph(["start", "S-0001"], checkout, repo)
    outcome = fgraph(RELATE, tmp_path / "project.worktrees" / "S-0001-the-title", repo)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: order is not related here: the branch {BRANCH} writes S-0001 alone",
    )


def test_the_help_of_relate_names_a_term_of_the_category_relation(
    checkout: Path, repo: FakeGit
) -> None:
    helped = fgraph(["relate", "--help"], checkout, repo)
    assert "or a term of the category relation" in " ".join(helped.out.split())
