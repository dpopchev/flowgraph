"""The criterion of S-0075: fgraph about a file lists the items whose commits touched it.

Run end to end through `run` on a record in the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
TASK_TITLE = "Add the listing"


def commit(repo: FakeGit, name: str, message: str, *more: str) -> str:
    """Write the file of that name, commit it and the files named after it under the message.

    The sha of the commit.
    """
    (repo.checkout / name).write_text(f"{message}\n", encoding="utf-8")
    return repo.commit_all(repo.checkout, message, name, *more)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A git repository holding the Story S-0001 and its Task T-0001, both completed.

    The commit of the Task added `work.txt`, that of the Story changed it and added `story.txt`.
    """
    tmp_path = repo.checkout
    fgraph(["add", "story", TITLE, *CRITERION], tmp_path, repo)
    fgraph(
        ["add", "task", TASK_TITLE, "--parent", "S-0001", "--output", "an output"], tmp_path, repo
    )
    fgraph(["start", "S-0001"], tmp_path, repo)
    fgraph(["start", "T-0001"], tmp_path, repo)
    task = commit(repo, "work.txt", "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", task], tmp_path, repo)
    (tmp_path / "story.txt").write_text("the Story\n", encoding="utf-8")
    story = commit(repo, "work.txt", "feat: land the Story", "story.txt")
    fgraph(["complete", "S-0001", "--commit", story], tmp_path, repo)
    return tmp_path


class TestAFileACommitOfATaskChanged:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(["about", "work.txt"], checkout, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_story_with_its_commit_then_the_task_under_it(
        self, about: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shas = {message: sha for sha, message in repo.subjects("main")}
        task = shas["feat: do the work of the Task"]
        story = shas["feat: land the Story"]
        assert about.out == f"S-0001  {story}  {TITLE}\n  T-0001  {task}  {TASK_TITLE}\n"


class TestAFileGivenFromADirectoryBelowTheTop:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        (checkout / "below").mkdir()
        (checkout / "below" / "up.txt").write_text("a file\n", encoding="utf-8")
        return fgraph(
            ["--dir", str(checkout / ".fgraph"), "about", "../work.txt"], checkout / "below", repo
        )

    def test_about_reads_the_path_from_that_directory(self, about: Outcome) -> None:
        assert "T-0001" in about.out


class TestAFileNoCommitOfTheRecordTouched:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        commit(repo, "other.txt", "chore: a commit of no item")
        return fgraph(["about", "other.txt"], checkout, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_says_so_in_one_line(self, about: Outcome) -> None:
        assert about.out == "no commit of the record touched other.txt\n"


class TestAFileACompletedStoryAboutATermChanged:
    @pytest.fixture
    def about(self, tmp_path: Path, repo: FakeGit) -> Outcome:
        top = repo.checkout
        for argv in [
            ["add", "term", "shipment", "--means", "a parcel on its way"],
            ["add", "story", TITLE, *CRITERION, "--about", "shipment"],
            ["add", "task", TASK_TITLE, "--parent", "S-0001", "--output", "an output"],
            ["start", "S-0001"],
            ["start", "T-0001"],
        ]:
            fgraph(argv, top, repo)
        story = commit(repo, "work.txt", "feat: land the Story")
        fgraph(["complete", "T-0001", "--commit", story], top, repo)
        fgraph(["complete", "S-0001", "--commit", story], top, repo)
        return fgraph(["about", "work.txt"], top, repo)

    def test_about_lists_the_term_with_the_story_that_touched_the_file(
        self, about: Outcome
    ) -> None:
        assert about.out.endswith("terms (1)\n    shipment  (S-0001)\n")
