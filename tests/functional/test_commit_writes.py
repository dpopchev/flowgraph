"""The criterion of committing a write: `fgraph add story` leaves one commit holding its file.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.development.git_command import GitError
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
STORY_FILE = ".fgraph/items/S-0001.toml"
OTHER_FILE = ".fgraph/items/S-0002.toml"


@dataclass(frozen=True)
class Step:
    """One write of the record: where it runs under tmp_path, and the commit it leaves there."""

    where: Path
    argv: tuple[str, ...]
    subject: str
    file: str


# The writes of one Story from its add to its start, then the moves of its Task in its worktree.
STEPS = (
    Step(Path("project"), tuple(ADD_STORY), "fgraph: add S-0001 in the record", STORY_FILE),
    Step(Path("project"), tuple(ADD_OTHER), "fgraph: add S-0002 in the record", OTHER_FILE),
    Step(
        Path("project"), tuple(ADD_TASK), "fgraph: add T-0001 of S-0001 in the record", STORY_FILE
    ),
    Step(
        Path("project"),
        ("amend", "S-0002", "--then", "one more"),
        "fgraph: amend S-0002 in the record",
        OTHER_FILE,
    ),
    Step(
        Path("project"),
        ("reorder", "S-0002", "--before", "S-0001"),
        "fgraph: reorder S-0002 before S-0001 in the record",
        ".fgraph/queue.toml",
    ),
    Step(Path("project"), ("start", "S-0001"), "fgraph: start S-0001 in the record", STORY_FILE),
    Step(WORKTREE, ("start", "T-0001"), "fgraph: start T-0001 of S-0001 in the record", STORY_FILE),
    Step(
        WORKTREE,
        ("complete", "T-0001", "--commit", "HEAD"),
        "fgraph: complete T-0001 of S-0001 in the record",
        STORY_FILE,
    ),
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def run_step(step: Step, tmp_path: Path, repo: FakeGit) -> Outcome:
    """Run the step where it runs, its word HEAD replaced by the commit that is HEAD there."""
    cwd = tmp_path / step.where
    argv = [repo.head(cwd).sha if word == "HEAD" else word for word in step.argv]
    return fgraph(argv, cwd, repo, **UNCHECKED)


def last_commit(repo: FakeGit, cwd: Path) -> tuple[str, list[str] | None]:
    """The subject of the last commit in cwd and the files it holds."""
    head = repo.head(cwd)
    return (head.message, repo.changed_files(head.sha))


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, on main with one commit holding `README` and a record.

    The commit holds the config.toml of the record, which turns the development on, and no item.
    """
    repo = FakeGit(tmp_path / "project")
    (repo.checkout / ".fgraph").mkdir()
    (repo.checkout / "README").write_text("a project\n", encoding="utf-8")
    (repo.checkout / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(repo.checkout, "first")
    return repo


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    return repo.checkout


class TestAStoryAddedInsideAGitRepository:
    @pytest.fixture
    def added(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(ADD_STORY, checkout, repo, **UNCHECKED)

    def test_the_history_holds_one_new_commit(self, added: Outcome, repo: FakeGit) -> None:
        assert len(repo.subjects("main")) == 2

    def test_the_commit_is_worded_by_fgraph(self, added: Outcome, repo: FakeGit) -> None:
        assert repo.head(repo.checkout).message == "fgraph: add S-0001 in the record"

    def test_the_commit_holds_only_the_file_of_the_story(
        self, added: Outcome, repo: FakeGit
    ) -> None:
        assert repo.changed_files(repo.head(repo.checkout).sha) == [STORY_FILE]

    def test_nothing_of_the_record_is_left_to_commit(self, added: Outcome, repo: FakeGit) -> None:
        assert repo.uncommitted(repo.checkout) == []


@pytest.mark.parametrize("last", range(len(STEPS)), ids=[step.subject for step in STEPS])
def test_a_write_leaves_its_commit_holding_only_its_file(
    last: int, repo: FakeGit, tmp_path: Path
) -> None:
    for step in STEPS[: last + 1]:
        run_step(step, tmp_path, repo)
    assert last_commit(repo, tmp_path / STEPS[last].where) == (
        STEPS[last].subject,
        [STEPS[last].file],
    )


def test_a_story_completed_on_main_leaves_its_commit(
    checkout: Path, repo: FakeGit, tmp_path: Path
) -> None:
    for step in STEPS:
        run_step(step, tmp_path, repo)
    repo.merge_branch(checkout, BRANCH, "feat: land S-0001")
    fgraph(["complete", "S-0001", "--commit", repo.head(checkout).sha], checkout, repo, **UNCHECKED)
    assert last_commit(repo, checkout) == ("fgraph: complete S-0001 in the record", [STORY_FILE])


def test_a_change_beside_the_record_stays_out_of_the_commit(checkout: Path, repo: FakeGit) -> None:
    (checkout / "notes.txt").write_text("a change of the development\n", encoding="utf-8")
    fgraph(ADD_STORY, checkout, repo, **UNCHECKED)
    assert (repo.uncommitted(checkout), last_commit(repo, checkout)[1]) == (
        ["notes.txt"],
        [STORY_FILE],
    )


def test_a_write_that_leaves_its_file_as_it_was_makes_no_commit(
    checkout: Path, repo: FakeGit
) -> None:
    fgraph(ADD_STORY, checkout, repo, **UNCHECKED)
    fgraph(["amend", "S-0001", "--then", "another"], checkout, repo, **UNCHECKED)
    assert repo.head(checkout).message == "fgraph: add S-0001 in the record"


def test_a_write_outside_a_git_work_tree_is_made_without_a_warning(
    tmp_path: Path, repo: FakeGit
) -> None:
    add_term = ["add", "term", "gate", "--means", "a check before a landing"]
    fgraph(add_term, tmp_path, repo, **UNCHECKED)
    outcome = fgraph([*ADD_STORY, "--about", "gate"], tmp_path, repo, **UNCHECKED)
    assert (outcome.status, outcome.out, outcome.err) == (0, "added S-0001\n", "")


class TestAnAddWhoseCommitGitRefuses:
    @pytest.fixture
    def refused(self, checkout: Path, repo: FakeGit) -> Outcome:
        def refuse(files: Sequence[Path], message: str) -> str:
            raise GitError("git commit failed: refused by the hook")

        return fgraph(
            ADD_STORY,
            checkout,
            repo,
            open_git=repo.open_git_but(commit_files=refuse),
            run_check=lambda command, directory: 0,
        )

    def test_add_exits_with_two(self, refused: Outcome) -> None:
        assert refused.status == 2

    def test_add_names_the_error_of_git(self, refused: Outcome) -> None:
        assert refused.err.splitlines()[-1:] == [
            "fgraph: error: git commit failed: refused by the hook"
        ]

    def test_the_file_of_the_story_is_removed_again(self, refused: Outcome, checkout: Path) -> None:
        assert not (checkout / STORY_FILE).exists()
