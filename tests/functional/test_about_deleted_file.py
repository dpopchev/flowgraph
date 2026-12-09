"""The criterion of S-0080: fgraph about a file a later commit deleted lists its items.

Run end to end through `run` on a record in the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

import json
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


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def commit(repo: FakeGit, cwd: Path, name: str, message: str, *more: str) -> str:
    """Write the file of that name, commit it and the files named after it under the message.

    The sha of the commit.
    """
    (cwd / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / name).write_text(f"{message}\n", encoding="utf-8")
    return repo.commit_all(cwd, message, name, *more)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main the temporary directory itself."""
    return FakeGit(tmp_path)


@pytest.fixture
def checkout(repo: FakeGit, tmp_path: Path) -> Path:
    """A git repository holding the Story S-0001 and its Task T-0001, both completed.

    The commit of the Task added `work.txt`, that of the Story changed it and added `story.txt`.
    """
    fgraph(["add", "story", TITLE, *CRITERION], tmp_path, repo)
    fgraph(
        ["add", "task", TASK_TITLE, "--parent", "S-0001", "--output", "an output"], tmp_path, repo
    )
    fgraph(["start", "S-0001"], tmp_path, repo)
    fgraph(["start", "T-0001"], tmp_path, repo)
    task = commit(repo, tmp_path, "work.txt", "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", task], tmp_path, repo)
    (tmp_path / "story.txt").write_text("the Story\n", encoding="utf-8")
    story = commit(repo, tmp_path, "work.txt", "feat: land the Story", "story.txt")
    fgraph(["complete", "S-0001", "--commit", story], tmp_path, repo)
    return tmp_path


def gone(repo: FakeGit, cwd: Path, name: str) -> None:
    """Add the file of that name in one commit of no item and delete it in the next."""
    commit(repo, cwd, name, f"chore: add {name}")
    (cwd / name).unlink()
    repo.commit_all(cwd, f"chore: delete {name}", name)


@pytest.fixture
def deleted(repo: FakeGit, checkout: Path) -> Path:
    """The checkout after a commit deleted `work.txt`, and three files of no item added, deleted."""
    (checkout / "work.txt").unlink()
    repo.commit_all(checkout, "chore: delete work.txt", "work.txt")
    gone(repo, checkout, "other.txt")
    gone(repo, checkout, "notes")
    gone(repo, checkout, "sub/gone.txt")
    return checkout


class TestAFileALaterCommitDeleted:
    @pytest.fixture
    def about(self, deleted: Path, repo: FakeGit) -> Outcome:
        return fgraph(["about", "work.txt"], deleted, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_story_with_its_commit_then_the_task_under_it(
        self, about: Outcome, deleted: Path, repo: FakeGit
    ) -> None:
        (task,) = [sha for sha, message in repo.subjects("main") if "the work of" in message]
        (story,) = [sha for sha, message in repo.subjects("main") if "land the Story" in message]
        assert about.out == f"S-0001  {story}  {TITLE}\n  T-0001  {task}  {TASK_TITLE}\n"

    def test_the_json_lists_the_story_under_touched_by(self, deleted: Path, repo: FakeGit) -> None:
        shown = fgraph(["about", "work.txt", "--format", "json"], deleted, repo).out
        assert [each["id"] for each in json.loads(shown)["touched_by"]] == ["S-0001"]


class TestADeletedFileNoCommitOfTheRecordTouched:
    @pytest.mark.parametrize("name", ["other.txt", "notes"], ids=["no-id", "term-name"])
    def test_a_deleted_file_no_commit_of_the_record_touched_is_said_so(
        self, deleted: Path, name: str, repo: FakeGit
    ) -> None:
        assert (
            fgraph(["about", name], deleted, repo).out
            == f"no commit of the record touched {name}\n"
        )


TEXTS = pytest.mark.parametrize(
    "text",
    ["S-00O1", "nothere.txt", "*.txt", "sub"],
    ids=["mistyped-id", "never-known", "pattern", "directory"],
)


class TestATextNoCommitChangedAsAFile:
    @TEXTS
    def test_a_text_no_commit_changed_as_a_file_is_refused(
        self, deleted: Path, text: str, repo: FakeGit
    ) -> None:
        assert fgraph(["about", text], deleted, repo).status == 2

    @TEXTS
    def test_a_refused_text_prints_nothing(self, deleted: Path, text: str, repo: FakeGit) -> None:
        assert fgraph(["about", text], deleted, repo).out == ""

    @TEXTS
    def test_the_refusal_names_the_text(self, deleted: Path, text: str, repo: FakeGit) -> None:
        assert f"'{text}'" in fgraph(["about", text], deleted, repo).err.splitlines()[-1]
