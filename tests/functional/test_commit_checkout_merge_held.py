"""The criterion of B-0248: fgraph commit names no file of the merge a landing holds in main.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The merge is held in the checkout of main, as `fgraph land` holds it
during its gate, while the Task is committed in the worktree of its Story.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
MESSAGE = ("--message", "feat: name the files")
ON = "[development]\nenabled = true\n"
NAMED = "changed: src/named.py"
WARNING = (
    "fgraph: warning: the checkout of main holds changes not committed: {files} "
    "-- the commit of T-0001 leaves them where they are\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def write(where: Path, name: str, text: str = "a change") -> None:
    """Write the file with the text and a newline, its parents made; commit nothing."""
    (where / name).parent.mkdir(parents=True, exist_ok=True)
    (where / name).write_text(f"{text}\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def worktree(repo: FakeGit) -> Path:
    """The worktree of a started Story whose T-0001 is started and names src/named.py, changed;
    main holds the merge of a branch bringing a.txt, written in the checkout and staged."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", NAMED]
    for argv in (ADD_STORY, [*add_task, "--check", "true"], ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    write(worktree, "src/named.py")
    write(checkout, "a.txt", "from the landing")
    repo.held = ({**repo.head(checkout).tree, "a.txt": b"from the landing\n"}, repo.head(checkout))
    return worktree


def commit(cwd: Path, repo: FakeGit) -> Outcome:
    """The outcome of fgraph commit T-0001, run in cwd."""
    return fgraph(["commit", "T-0001", *MESSAGE], cwd, repo, **UNCHECKED)


def test_the_files_of_the_merge_give_no_warning(worktree: Path, repo: FakeGit) -> None:
    assert commit(worktree, repo).err == ""


def test_the_committed_line_is_printed_alone(worktree: Path, repo: FakeGit) -> None:
    outcome = commit(worktree, repo)
    sha = repo.head(worktree).sha
    assert (outcome.out, outcome.err) == (f"committed T-0001 of S-0001 at {sha}\n", "")


def test_a_file_written_in_main_beside_the_merge_is_named_alone(
    worktree: Path, repo: FakeGit
) -> None:
    write(repo.checkout, "c.txt")
    assert commit(worktree, repo).err == WARNING.format(files="c.txt")


def test_a_file_of_the_merge_changed_again_is_named(worktree: Path, repo: FakeGit) -> None:
    write(repo.checkout, "a.txt", "changed after the merge")
    assert commit(worktree, repo).err == WARNING.format(files="a.txt")


def test_a_merge_held_by_hand_clean_and_untouched_says_nothing(
    worktree: Path, repo: FakeGit
) -> None:
    repo.held = (repo.head(repo.checkout).tree, repo.head(repo.checkout))
    (repo.checkout / "a.txt").unlink()
    assert commit(worktree, repo).err == ""
