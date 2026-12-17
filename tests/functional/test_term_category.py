"""The criterion of S-0344: fgraph amend TERM --category WORD gives a term its category.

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
CUSTOMER = ["add", "term", "customer", "--means", "the one who buys"]
GATE = ["add", "term", "gate", "--means", "a check"]
SPRINT = ["add", "term", "sprint", "--means", "a stretch of work"]
GIVE = ["amend", "customer", "--category", "actor"]
BACK = ["amend", "customer", "--category", "none"]
BRANCH = "wi/S-0001-the-title"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def customer_file(checkout: Path) -> str:
    """The text of the file of the term customer."""
    return (checkout / ".fgraph" / "terms" / "customer.toml").read_text(encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with one commit, whose record holds customer, gate and sprint."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(
        "[git]\ncommit = true\n[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "first")
    for argv in (CUSTOMER, GATE, SPRINT):
        fgraph(argv, path, repo)
    return path


def test_the_category_is_given_and_said(checkout: Path, repo: FakeGit) -> None:
    outcome = fgraph(GIVE, checkout, repo)
    assert (outcome.status, outcome.out, 'category = "actor"\n' in customer_file(checkout)) == (
        0,
        "gave customer the category actor\n",
        True,
    )


def test_the_move_commits_the_term_file_alone(checkout: Path, repo: FakeGit) -> None:
    fgraph(GIVE, checkout, repo)
    assert (
        repo.head(checkout).message,
        repo.changed_files(repo.head(checkout).sha),
    ) == (
        "fgraph: give term customer the category actor in the record",
        [".fgraph/terms/customer.toml"],
    )


def test_the_category_is_taken_back_and_the_file_is_as_it_was(
    checkout: Path, repo: FakeGit
) -> None:
    before = customer_file(checkout)
    fgraph(GIVE, checkout, repo)
    outcome = fgraph(BACK, checkout, repo)
    assert (outcome.status, outcome.out, customer_file(checkout)) == (
        0,
        "took back the category of customer\n",
        before,
    )


def test_a_term_with_no_category_keeps_its_file_whole(checkout: Path, repo: FakeGit) -> None:
    assert customer_file(checkout).splitlines()[:2] == [
        'name = "customer"',
        'meaning = "the one who buys"',
    ]
    assert "category" not in customer_file(checkout)


def test_a_category_is_changed_to_another(checkout: Path, repo: FakeGit) -> None:
    fgraph(GIVE, checkout, repo)
    outcome = fgraph(["amend", "customer", "--category", "workflow"], checkout, repo)
    assert (outcome.status, 'category = "workflow"\n' in customer_file(checkout)) == (0, True)


def test_a_rename_keeps_the_category(checkout: Path, repo: FakeGit) -> None:
    fgraph(GIVE, checkout, repo)
    fgraph(["amend", "customer", "--name", "client"], checkout, repo)
    renamed = (checkout / ".fgraph" / "terms" / "client.toml").read_text(encoding="utf-8")
    assert 'category = "actor"\n' in renamed


def test_a_word_outside_the_four_is_refused_naming_them_and_none(
    checkout: Path, repo: FakeGit, capfd: pytest.CaptureFixture[str]
) -> None:
    head = repo.head(checkout).sha
    capfd.readouterr()
    status = fgraph(["amend", "customer", "--category", "thing"], checkout, repo).status
    assert (status, capfd.readouterr().err.splitlines()[-1], repo.head(checkout).sha) == (
        2,
        "fgraph amend: error: argument --category: invalid choice: 'thing' "
        "(choose from 'workflow', 'activity', 'actor', 'relation', 'none')",
        head,
    )


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ["amend", "gate", "--category", "actor"],
            "fgraph: error: gate cannot take a category: it is a term of the process",
        ),
        (
            ["amend", "customer", "--category", "none"],
            "fgraph: error: customer has no category",
        ),
        (
            [*GIVE, "--means", "x"],
            "fgraph: error: customer has no --means: --category is given alone",
        ),
        (
            [*GIVE, "--side", "process"],
            "fgraph: error: customer has no --side: --category is given alone",
        ),
        (
            ["amend", "S-0001", "--category", "actor"],
            "fgraph: error: S-0001 has no category: only a term is given one by it",
        ),
    ],
    ids=["process-name", "none-on-none", "beside-means", "beside-side", "item"],
)
def test_a_category_refused_exits_2_naming_the_cause_and_writes_nothing(
    checkout: Path, repo: FakeGit, argv: list[str], said: str
) -> None:
    head = repo.head(checkout).sha
    outcome = fgraph(argv, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == ((2, said), head)


def test_a_term_put_on_the_process_refuses_a_category(checkout: Path, repo: FakeGit) -> None:
    fgraph(["amend", "sprint", "--side", "process"], checkout, repo)
    outcome = fgraph(["amend", "sprint", "--category", "actor"], checkout, repo)
    assert last_error(outcome) == (
        2,
        "fgraph: error: sprint cannot take a category: it is a term of the process",
    )


def test_a_term_with_a_category_refuses_the_side_of_the_process_naming_the_way_back(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(GIVE, checkout, repo)
    outcome = fgraph(["amend", "customer", "--side", "process"], checkout, repo)
    assert last_error(outcome) == (
        2,
        "fgraph: error: customer has the category actor: take it back with --category none",
    )


def test_a_term_with_the_category_already_is_refused(checkout: Path, repo: FakeGit) -> None:
    fgraph(GIVE, checkout, repo)
    assert last_error(fgraph(GIVE, checkout, repo)) == (
        2,
        "fgraph: error: customer is of the category actor already",
    )


def test_add_term_takes_no_category(
    checkout: Path, repo: FakeGit, capfd: pytest.CaptureFixture[str]
) -> None:
    capfd.readouterr()
    argv = ["add", "term", "order", "--means", "x", "--category", "actor"]
    assert fgraph(argv, checkout, repo).status == 2


def test_a_branch_of_a_work_item_refuses_it(checkout: Path, repo: FakeGit, tmp_path: Path) -> None:
    fgraph(["add", "story", "the title", *CRITERION], checkout, repo)
    task = ["add", "task", "a task", "--parent", "S-0001", "--output", "o", "--check", "make"]
    fgraph(task, checkout, repo)
    started = fgraph(["start", "S-0001"], checkout, repo)
    assert started.status == 0, started.err
    outcome = fgraph(GIVE, tmp_path / "project.worktrees" / "S-0001-the-title", repo)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: customer is not given a category here: the branch {BRANCH} "
        "writes S-0001 alone",
    )
