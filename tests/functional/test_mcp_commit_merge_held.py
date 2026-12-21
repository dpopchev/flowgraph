"""The criterion of B-0248 through the server: commit names no file of the merge a landing holds.

Run in process, `fgraph mcp`, on the fake git of tests/functional/fake_git.py with the development
on: the merge is held in the checkout of main, as `fgraph land` holds it during its gate, while the
Task is committed in the worktree of its Story. The answer is every text item of the reply, read
in turn: the committed line alone, and a warning only for a file written in main beside the merge.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Session, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a title", "--parent", "S-0001"),
    *("--output", "changed: src/named.py", "--check", "true"),
]
SLUG = "S-0001-raise-the-stories-fgraph"
MESSAGE = "feat: name the files"
WARNING = (
    "fgraph: warning: the checkout of main holds changes not committed: {files} "
    "-- the commit of T-0001 leaves them where they are\n"
)


def effects(repo: FakeGit) -> Effects:
    """The fake git of the repository, the configuration read, every check passing."""
    return {"open_git": repo.open_git, "load_config": read_config, **UNCHECKED}


def write(where: Path, name: str, text: str = "a change") -> None:
    """Write the file with the text and a newline, its parents made; commit nothing."""
    (where / name).parent.mkdir(parents=True, exist_ok=True)
    (where / name).write_text(f"{text}\n", encoding="utf-8")


def text_items(reply: dict) -> list[str]:
    """The text of each item of the content of a tool reply, in turn."""
    return [item["text"] for item in reply["result"]["content"]]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test: the development on, S-0001 started, its T-0001 started."""
    repository = FakeGit(tmp_path / "project")
    checkout = repository.checkout
    record = checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repository.commit_all(checkout, "chore: turn the development on")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph_on_fake(argv, checkout, repository, **UNCHECKED)
    worktree = checkout.parent / "project.worktrees" / SLUG
    fgraph_on_fake(["start", "T-0001"], worktree, repository, **UNCHECKED)
    write(worktree, "src/named.py")
    write(checkout, "a.txt", "from the landing")
    tree = {**repository.head(checkout).tree, "a.txt": b"from the landing\n"}
    repository.held = (tree, repository.head(checkout))
    return repository


@pytest.fixture
def worktree(repo: FakeGit) -> Path:
    """The worktree of S-0001, where T-0001 is committed."""
    return repo.checkout.parent / "project.worktrees" / SLUG


@pytest.fixture
def reply(repo: FakeGit, worktree: Path) -> dict:
    """The reply of the tool to the commit of T-0001 in its worktree, main holding the merge."""
    session = Session(worktree, **effects(repo))
    return session.call("commit", directory=str(worktree), id="T-0001", message=MESSAGE)


def test_the_commit_answers_one_text_item(reply: dict) -> None:
    assert len(text_items(reply)) == 1


def test_the_committed_line_is_the_one_answer(reply: dict, repo: FakeGit, worktree: Path) -> None:
    sha = repo.head(worktree).sha
    assert text_items(reply) == [f"committed T-0001 of S-0001 at {sha}\n"]


def test_a_file_written_beside_the_merge_is_named_in_the_answer(
    repo: FakeGit, worktree: Path
) -> None:
    write(repo.checkout, "c.txt")
    session = Session(worktree, **effects(repo))
    reply = session.call("commit", directory=str(worktree), id="T-0001", message=MESSAGE)
    assert WARNING.format(files="c.txt") in text_items(reply)
