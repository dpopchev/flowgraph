"""B-0266: a start with the development on is refused while git config fgraph.record is absolute.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py: with an
absolute value the worktree of a started work item and the checkout read one record folder, so the
start of the work item says so and writes nothing; a relative value and the development off start.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.development.record_relative import FindValue
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "A thing works", *CRITERION]
ADD_TASK = ["add", "task", "Do the thing", "--parent", "S-0001", "--output", "the thing"]
CHECKED = [*ADD_TASK, "--check", "make test"]
NAMED = "record"
LINE = (
    "fgraph: error: S-0001 cannot start: git config fgraph.record names {}, an absolute path, and"
    " its worktree would read the record of main -- name a path relative to the root of the"
    " repository with git config fgraph.record PATH"
)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def fixed(value: str) -> FindValue:
    """The find_value of a run whose key holds the value."""
    return lambda directory: value


def run(argv: Sequence[str], repo: FakeGit, value: str) -> Outcome:
    """Run the command in the checkout, the key naming the record, its value typed as given."""
    return fgraph_on_fake(
        argv,
        repo.checkout,
        repo,
        record=False,
        run_check=lambda command, directory: 0,
        make_dir=Path.mkdir,
        find_named=repo.find_named,
        find_value=fixed(value),
    )


def keyed(repo: FakeGit, enabled: bool, task: Sequence[str]) -> str:
    """A Story with a Task in the record of the checkout, the key set; its absolute value."""
    path = repo.checkout
    record = path / NAMED
    record.mkdir()
    (record / "config.toml").write_text(f"[development]\nenabled = {str(enabled).lower()}\n")
    (path / ".gitignore").write_text(f"{NAMED}/\n", encoding="utf-8")
    repo.commit_all(path, "first")
    for argv in (ADD_STORY, task):
        assert run(["--dir", str(record), *argv], repo, "").status == 0
    repo.config["fgraph.record"] = str(record)
    return str(record)


class TestTheStartOfAWorkItemUnderAnAbsoluteKey:
    def test_it_exits_with_two_naming_the_value(self, repo: FakeGit) -> None:
        value = keyed(repo, True, CHECKED)
        assert run(["start", "S-0001"], repo, value).status == 2

    def test_it_says_the_value_is_absolute_in_one_line(self, repo: FakeGit) -> None:
        value = keyed(repo, True, CHECKED)
        assert run(["start", "S-0001"], repo, value).err.splitlines()[-1] == LINE.format(value)

    def test_it_makes_no_branch(self, repo: FakeGit) -> None:
        value = keyed(repo, True, CHECKED)
        run(["start", "S-0001"], repo, value)
        assert sorted(repo.heads) == ["main"]

    def test_it_leaves_the_story_in_the_backlog(self, repo: FakeGit) -> None:
        value = keyed(repo, True, CHECKED)
        run(["start", "S-0001"], repo, value)
        assert run(["status"], repo, value).out.startswith("Backlog (1)")

    def test_a_relative_value_starts_it(self, repo: FakeGit) -> None:
        keyed(repo, True, CHECKED)
        assert run(["start", "S-0001"], repo, NAMED).status == 0

    def test_the_development_off_starts_it_under_the_absolute_value(self, repo: FakeGit) -> None:
        value = keyed(repo, False, ADD_TASK)
        assert run(["start", "S-0001"], repo, value).status == 0
