"""A line noted with --governs: fgraph about its file lists it first, whatever the disk holds.

Run end to end through `run` on a record in the fake of the port of git,
tests/functional/fake_git.py; no git process is started (F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
TASK_TITLE = "Add the listing"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def commit(repo: FakeGit, name: str, message: str, *more: str) -> str:
    """Write the file of that name, commit it and the files named after it under the message.

    The sha of the commit.
    """
    (repo.checkout / name).write_text(f"{message}\n", encoding="utf-8")
    return repo.commit_all(repo.checkout, message, name, *more)


LINE = "keep the work flat"
NOTE = ["note", "S-0001", "--decision", LINE]


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """A git repository holding the Story S-0001 and its Task T-0001, both completed.

    The commit of the Task added `work.txt`, that of the Story changed it.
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
    story = commit(repo, "work.txt", "feat: land the Story")
    fgraph(["complete", "S-0001", "--commit", story], tmp_path, repo)
    (tmp_path / "below").mkdir()
    return tmp_path


class TestAFileGovernedFromADirectoryBelowTheTop:
    @pytest.fixture
    def noted(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(
            ["--dir", str(checkout / ".fgraph"), *NOTE, "--governs", "../work.txt"],
            checkout / "below",
            repo,
        )

    def test_note_exits_with_zero(self, noted: Outcome) -> None:
        assert noted.status == 0

    def test_show_lists_the_line_with_the_path_from_the_top(
        self, noted: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert f"  decision  2026-01-01 UTC  S-0001#1  {LINE}  (governs work.txt)\n" in (
            fgraph(["show", "S-0001"], checkout, repo).out
        )

    def test_about_lists_the_line_before_the_items_whose_commits_touched_the_file(
        self, noted: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shas = {message: sha for sha, message in repo.subjects("main")}
        task = shas["feat: do the work of the Task"]
        story = shas["feat: land the Story"]
        assert fgraph(["about", "work.txt"], checkout, repo).out == (
            f"Governed by\n  decision  2026-01-01 UTC  S-0001#1  {LINE}\n"
            f"S-0001  {story}  {TITLE}\n  T-0001  {task}  {TASK_TITLE}\n"
        )


class TestAFileNoDiskHoldsAndNoCommitTouched:
    @pytest.fixture
    def about(self, checkout: Path, repo: FakeGit) -> Outcome:
        fgraph(["note", "S-0001", "--decision", LINE, "--governs", "later.txt"], checkout, repo)
        return fgraph(["about", "later.txt"], checkout, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_line_alone(self, about: Outcome) -> None:
        assert about.out == f"Governed by\n  decision  2026-01-01 UTC  S-0001#1  {LINE}\n"


class TestAFileNoLineGoverns:
    def test_about_it_is_still_refused_when_the_disk_holds_none(
        self, checkout: Path, repo: FakeGit
    ) -> None:
        assert fgraph(["about", "later.txt"], checkout, repo).status == 2
