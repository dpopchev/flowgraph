"""The criterion of the named files: a Task is completed only at a commit its brief names.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). With the development on, `fgraph complete` of a Task at a commit
that changed a file the title, the output and the description of the Task do not name is refused
(S-0142).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
LINE = (
    "fgraph: error: T-0001 cannot complete: the commit {sha} changed what its brief does not "
    "name: {files}"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def add_task(output: str, title: str, description: str, check: str) -> list[str]:
    """The argv that adds T-0001 under S-0001, its description only when it is not blank."""
    argv = ["add", "task", title, "--parent", "S-0001", "--output", output]
    if check:
        argv += ["--check", check]
    return [*argv, "--description", description] if description.strip() else argv


def started_task(
    repo: FakeGit,
    output: str,
    *,
    title: str = "a title",
    description: str = "",
    check: str = "true",
) -> Path:
    """The worktree of a started Story that holds T-0001, started, with the texts given."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    task = add_task(output, title, description, check)
    for argv in (ADD_STORY, task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def committed(where: Path, repo: FakeGit, *names: str) -> str:
    """Write each file in where, commit them together and give the sha of that commit."""
    for name in names:
        (where / name).parent.mkdir(parents=True, exist_ok=True)
        (where / name).write_text("text\n", encoding="utf-8")
    return repo.commit_all(where, "feat: change the files", *names)


def complete(where: Path, repo: FakeGit, sha: str, item: str = "T-0001") -> Outcome:
    """Complete the item in where at the commit given."""
    return fgraph(["complete", item, "--commit", sha], where, repo, **GATED)


def last_line(refused: Outcome) -> list[str]:
    """The last line of the error output of a run, as a list of at most one."""
    return refused.err.splitlines()[-1:]


class TestATaskCompletedAtACommitThatChangedAFileItsBriefDoesNotName:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        return started_task(repo, "changed: src/named.py")

    @pytest.fixture
    def sha(self, worktree: Path, repo: FakeGit) -> str:
        return committed(worktree, repo, "src/named.py", "other.txt")

    def test_complete_exits_with_two_and_names_the_task_the_commit_and_the_file(
        self, worktree: Path, sha: str, repo: FakeGit
    ) -> None:
        refused = complete(worktree, repo, sha)
        said = LINE.format(sha=sha, files="other.txt")
        assert (refused.status, last_line(refused)) == (2, [said])

    def test_the_branch_stays_on_the_commit_it_was_on(
        self, worktree: Path, sha: str, repo: FakeGit
    ) -> None:
        complete(worktree, repo, sha)
        assert repo.head(worktree).sha == sha

    def test_the_task_stays_started(self, worktree: Path, sha: str, repo: FakeGit) -> None:
        complete(worktree, repo, sha)
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], worktree, repo, **GATED).out


def test_every_file_the_brief_does_not_name_is_listed(repo: FakeGit) -> None:
    worktree = started_task(repo, "changed: src/named.py")
    sha = committed(worktree, repo, "src/named.py", "other.txt", "docs/more.md")
    refused = complete(worktree, repo, sha)
    assert last_line(refused) == [LINE.format(sha=sha, files="docs/more.md, other.txt")]


def test_the_check_of_the_task_is_not_run_for_a_commit_out_of_its_brief(repo: FakeGit) -> None:
    worktree = started_task(repo, "changed: src/named.py", check="exit 3")
    sha = committed(worktree, repo, "src/named.py", "other.txt")
    refused = complete(worktree, repo, sha)
    assert last_line(refused) == [LINE.format(sha=sha, files="other.txt")]


def test_a_brief_that_names_no_file_is_refused_for_the_file_changed(repo: FakeGit) -> None:
    worktree = started_task(repo, "an output")
    sha = committed(worktree, repo, "work.txt")
    refused = complete(worktree, repo, sha)
    assert last_line(refused) == [LINE.format(sha=sha, files="work.txt")]


def test_a_task_of_a_record_git_ignores_is_refused_the_same(repo: FakeGit) -> None:
    checkout = repo.checkout
    (checkout / ".gitignore").write_text(".fgraph/\n", encoding="utf-8")
    repo.ignore(".fgraph/")
    repo.commit_all(checkout, "first", ".gitignore")
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    task = add_task("an output", "a title", "", "true")
    for argv in (ADD_STORY, task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    sha = repo.head(checkout).sha
    refused = complete(checkout, repo, sha)
    assert (refused.status, last_line(refused)) == (
        2,
        [LINE.format(sha=sha, files=".gitignore")],
    )


@pytest.mark.parametrize(
    ("title", "output", "description"),
    [
        ("Change src/named.py", "an output", ""),
        ("a title", "changed: src/named.py", ""),
        ("a title", "an output", "the file src/named.py (12 lines)."),
    ],
    ids=["title", "output", "description"],
)
def test_a_commit_of_the_files_the_brief_names_is_completed(
    repo: FakeGit, title: str, output: str, description: str
) -> None:
    worktree = started_task(repo, output, title=title, description=description)
    sha = committed(worktree, repo, "src/named.py")
    done = complete(worktree, repo, sha)
    assert (done.status, done.out) == (0, f"completed T-0001 of S-0001 at {sha}\n")


def test_a_file_under_a_directory_named_with_a_trailing_slash_is_completed(
    repo: FakeGit,
) -> None:
    worktree = started_task(repo, "created: the tests under tests/unit/")
    sha = committed(worktree, repo, "tests/unit/a/test_x.py")
    assert complete(worktree, repo, sha).status == 0


def test_a_commit_of_the_record_alone_is_completed(repo: FakeGit) -> None:
    worktree = started_task(repo, "an output")
    sha = repo.head(worktree).sha
    assert complete(worktree, repo, sha).status == 0


def test_a_task_is_completed_with_the_development_off(repo: FakeGit) -> None:
    checkout = repo.checkout
    committed(checkout, repo, "first.txt")
    task = add_task("an output", "a title", "", "")
    for argv in (ADD_STORY, task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    sha = committed(checkout, repo, "work.txt")
    assert complete(checkout, repo, sha).status == 0


def test_a_task_is_completed_outside_a_git_work_tree(repo: FakeGit) -> None:
    where = repo.checkout.parent / "plain"
    (where / ".fgraph").mkdir(parents=True)
    (where / ".fgraph" / "config.toml").write_text(ON, encoding="utf-8")
    task = add_task("an output", "a title", "", "true")
    for argv in (ADD_STORY, task, ["start", "S-0001"], ["start", "T-0001"]):
        fgraph(argv, where, repo, **GATED)
    assert complete(where, repo, "c6e0f15").status == 0


def test_a_work_item_completed_by_hand_is_not_asked(repo: FakeGit) -> None:
    worktree = started_task(repo, "changed: work.txt")
    complete(worktree, repo, committed(worktree, repo, "work.txt"))
    committed(worktree, repo, "other.txt")
    checkout = repo.checkout
    repo.merge_branch(checkout, BRANCH, "feat: land S-0001")
    assert complete(checkout, repo, repo.head(checkout).sha, "S-0001").status == 0


def test_a_landing_is_not_asked(repo: FakeGit) -> None:
    worktree = started_task(repo, "changed: work.txt")
    complete(worktree, repo, committed(worktree, repo, "work.txt"))
    committed(worktree, repo, "other.txt")
    landed = fgraph(
        ["land", "S-0001", "--message", "feat: land S-0001"], repo.checkout, repo, **GATED
    )
    assert landed.status == 0
