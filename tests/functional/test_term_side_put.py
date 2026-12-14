"""The criterion of S-0308: fgraph amend TERM --side process puts a term on the side of the process.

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
SPRINT = ["add", "term", "sprint", "--means", "a stretch of work"]
GATE = ["add", "term", "gate", "--means", "a check"]
PUT = ["amend", "sprint", "--side", "process"]
BACK = ["amend", "sprint", "--side", "project"]
BRANCH = "wi/S-0001-the-title"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


def side_of_sprint(checkout: Path, repo: FakeGit) -> str:
    """The heading of fgraph terms under which sprint is listed."""
    side = ""
    for line in fgraph(["terms"], checkout, repo).out.splitlines():
        if line and not line.startswith(" "):
            side = line.split(" ")[0]
        elif line.split()[:1] == ["sprint"]:
            return side
    return ""


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with one commit, whose record holds sprint and gate."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(
        "[git]\ncommit = true\n[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "first")
    for argv in (SPRINT, GATE):
        fgraph(argv, path, repo)
    return path


def test_a_term_put_on_the_process_is_listed_under_it(checkout: Path, repo: FakeGit) -> None:
    outcome = fgraph(PUT, checkout, repo)
    assert (outcome.status, side_of_sprint(checkout, repo)) == (0, "process")


def test_a_term_put_back_is_listed_under_the_project(checkout: Path, repo: FakeGit) -> None:
    fgraph(PUT, checkout, repo)
    outcome = fgraph(BACK, checkout, repo)
    assert (outcome.status, side_of_sprint(checkout, repo)) == (0, "project")


def test_a_term_put_on_the_process_is_still_amended_renamed_and_removed(
    checkout: Path, repo: FakeGit
) -> None:
    statuses = (
        fgraph(PUT, checkout, repo).status,
        fgraph(["amend", "sprint", "--means", "a new word"], checkout, repo).status,
        fgraph(["amend", "sprint", "--name", "cycle"], checkout, repo).status,
        fgraph(["remove", "cycle", "--reason", "gone"], checkout, repo).status,
    )
    assert statuses == (0, 0, 0, 0)


def test_a_term_put_on_the_process_and_renamed_stays_under_it(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(PUT, checkout, repo)
    fgraph(["amend", "sprint", "--name", "cycle"], checkout, repo)
    listed = fgraph(["terms"], checkout, repo).out
    assert listed.split("process (")[1].count("cycle") == 1


def test_one_of_the_22_names_is_refused_and_nothing_is_written(
    checkout: Path, repo: FakeGit
) -> None:
    head = repo.head(checkout).sha
    outcome = fgraph(["amend", "gate", "--side", "project"], checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == (
        (2, "fgraph: error: gate cannot be put on a side: it is a term of the process"),
        head,
    )


def test_the_move_says_what_was_done_and_commits_the_term_file_alone(
    checkout: Path, repo: FakeGit
) -> None:
    outcome = fgraph(PUT, checkout, repo)
    assert (
        outcome.out,
        repo.head(checkout).message,
        repo.changed_files(repo.head(checkout).sha),
    ) == (
        "put sprint on the side of the process\n",
        "fgraph: put term sprint on the side of the process in the record",
        [".fgraph/terms/sprint.toml"],
    )


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            [*PUT, "--means", "x"],
            "fgraph: error: sprint has no --means: --side is given alone",
        ),
        (
            [*PUT, "--name", "cycle"],
            "fgraph: error: sprint has no --name: --side is given alone",
        ),
        (
            ["amend", "S-0001", "--side", "process"],
            "fgraph: error: S-0001 has no side: only a term is put on a side by it",
        ),
    ],
    ids=["beside-means", "beside-name", "item"],
)
def test_a_side_given_beside_another_part_or_on_an_item_is_refused(
    checkout: Path, repo: FakeGit, argv: list[str], said: str
) -> None:
    head = repo.head(checkout).sha
    outcome = fgraph(argv, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == ((2, said), head)


def test_a_term_on_the_side_already_is_refused_and_nothing_is_written(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(PUT, checkout, repo)
    head = repo.head(checkout).sha
    outcome = fgraph(PUT, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == (
        (2, "fgraph: error: sprint is of the process already"),
        head,
    )


def test_a_branch_of_a_work_item_refuses_it(checkout: Path, repo: FakeGit, tmp_path: Path) -> None:
    fgraph(["add", "story", "the title", *CRITERION], checkout, repo)
    task = ["add", "task", "a task", "--parent", "S-0001", "--output", "o", "--check", "make"]
    fgraph(task, checkout, repo)
    started = fgraph(["start", "S-0001"], checkout, repo)
    assert started.status == 0, started.err
    outcome = fgraph(PUT, tmp_path / "project.worktrees" / "S-0001-the-title", repo)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: sprint is not put on a side here: the branch {BRANCH} writes S-0001 alone",
    )
