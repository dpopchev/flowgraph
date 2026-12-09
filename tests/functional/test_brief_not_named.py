"""The criterion of S-0153: fgraph brief --not-named lists the files the brief does not name.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The
Task is started in the worktree of its Story, where its work is.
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
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(
    tmp_path: Path,
    output: str,
    repo: FakeGit,
    *,
    title: str = "a title",
    description: str = "",
    start_task: bool = True,
) -> Path:
    """The worktree of a started Story whose T-0001 has the three texts, started when asked."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", title, "--parent", "S-0001", "--output", output, "--check", "true"]
    if description.strip():
        add_task += ["--description", description]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    if start_task:
        fgraph(["start", "T-0001"], worktree, repo)
    return worktree


def changed(where: Path, *names: str) -> None:
    """Write each file with a change and a newline, its parents made; commit nothing."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("a change\n", encoding="utf-8")


def not_named(cwd: Path, repo: FakeGit, *argv: str) -> Outcome:
    """The outcome of fgraph brief S-0001 --not-named with the arguments, run in cwd."""
    return fgraph(["brief", "S-0001", "--not-named", *argv], cwd, repo)


class TestTheFilesChangedThatTheBriefDoesNotName:
    @pytest.fixture
    def worktree(self, tmp_path: Path, repo: FakeGit) -> Path:
        worktree = started_task(tmp_path, "changed: src/named.py", repo)
        changed(worktree, "src/named.py", "other.txt")
        return worktree

    def test_it_lists_the_file_the_brief_does_not_name_and_not_the_one_it_names(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        listed = not_named(worktree, repo)
        assert (listed.status, listed.out) == (0, "other.txt\n")

    def test_run_on_main_it_lists_the_files_of_the_worktree(
        self, worktree: Path, tmp_path: Path, repo: FakeGit
    ) -> None:
        assert not_named(repo.checkout, repo).out == "other.txt\n"

    def test_with_format_json_it_prints_a_json_list(self, worktree: Path, repo: FakeGit) -> None:
        assert not_named(worktree, repo, "--format", "json").out == '["other.txt"]\n'

    def test_it_writes_nothing(self, worktree: Path, repo: FakeGit) -> None:
        before = (repo.head(worktree).sha, repo.uncommitted(worktree))
        not_named(worktree, repo)
        assert (
            repo.head(worktree).sha,
            repo.uncommitted(worktree),
        ) == before

    def test_the_brief_without_the_option_prints_as_before(
        self, worktree: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "S-0001"], worktree, repo).out
        brief = fgraph(["brief", "S-0001"], worktree, repo)
        assert (brief.status, brief.out.startswith(shown)) == (0, True)


def test_a_tracked_file_changed_a_staged_file_and_a_new_file_are_listed_by_path(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = started_task(tmp_path, "an output", repo)
    changed(worktree, "notes.md")
    repo.commit_all(worktree, "docs: add notes", "notes.md")
    (worktree / "notes.md").write_text("a change\nanother\n", encoding="utf-8")
    changed(worktree, "staged.txt")
    changed(worktree, "new.txt")
    assert not_named(worktree, repo).out == "new.txt\nnotes.md\nstaged.txt\n"


def test_a_file_under_a_directory_named_with_a_trailing_slash_is_not_listed(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = started_task(tmp_path, "created: the tests under tests/unit/", repo)
    changed(worktree, "tests/unit/a/test_x.py", "other.txt")
    assert not_named(worktree, repo).out == "other.txt\n"


@pytest.mark.parametrize(
    ("title", "description"),
    [
        pytest.param("Change src/named.py", "", id="title"),
        pytest.param("a title", "the file src/named.py (12 lines).", id="description"),
    ],
)
def test_a_file_named_by_the_title_or_the_description_is_not_listed(
    tmp_path: Path, title: str, description: str, repo: FakeGit
) -> None:
    worktree = started_task(tmp_path, "an output", repo, title=title, description=description)
    changed(worktree, "src/named.py", "other.txt")
    assert not_named(worktree, repo).out == "other.txt\n"


def test_a_file_of_the_record_is_not_listed(tmp_path: Path, repo: FakeGit) -> None:
    worktree = started_task(tmp_path, "an output", repo)
    config = worktree / ".fgraph" / "config.toml"
    config.write_text(config.read_text(encoding="utf-8") + "# a note\n", encoding="utf-8")
    changed(worktree, "other.txt")
    assert not_named(worktree, repo).out == "other.txt\n"


def test_a_clean_worktree_lists_nothing(tmp_path: Path, repo: FakeGit) -> None:
    worktree = started_task(tmp_path, "an output", repo)
    listed = not_named(worktree, repo)
    assert (listed.status, listed.out) == (0, "")


def test_a_work_item_with_no_started_task_lists_the_files_changed_on_its_branch(
    tmp_path: Path,
    repo: FakeGit,
) -> None:
    worktree = started_task(tmp_path, "changed: src/named.py", repo, start_task=False)
    changed(worktree, "src/named.py", "other.txt")
    repo.commit_all(worktree, "chore: add a stray", "other.txt")
    listed = not_named(worktree, repo)
    assert (listed.status, listed.out) == (0, "other.txt\n")


def test_a_record_outside_a_git_work_tree_is_refused(tmp_path: Path, repo: FakeGit) -> None:
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", "an output"]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, tmp_path, repo)
    refused = not_named(tmp_path, repo)
    said = (
        "fgraph: error: S-0001 has no files changed to read: "
        "the record is not inside a git work tree"
    )
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [said])
