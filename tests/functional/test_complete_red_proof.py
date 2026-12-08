"""The criterion of B-0047: a Task whose check held before its first work commit is not completed.

Run end to end through `run` on a real git repository in a temporary directory, never a faked
git; the identity of its commits comes from the environment and no git config is read. The
Task is started, worked on through fgraph commit and completed in the worktree of its Story.
Before is the parent of the first commit on the branch whose subject cites the Task, so record
commits and merges of main do not move it; a Task added with --guard is the way out.
"""

import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import run_gate, run_quiet
from tests.functional.command import Effects, Outcome
from tests.functional.command import fgraph_on_git as fgraph

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate, "run_red": run_quiet}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
WAY_OUT = "if it is a guard, remove T-0001 and add it again with fgraph add task --guard"


@dataclass(frozen=True)
class Refused:
    """A complete of T-0001 at its first work commit: the worktree, that commit, HEAD and it."""

    worktree: Path
    first: str
    before: str
    refused: Outcome


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def started_task(tmp_path: Path, check: str, *extra: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, whose check is the command."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001"]
    add_task += ["--output", "changed: work.txt more.txt", "--check", check, *extra]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, **GATED)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, **GATED)
    return worktree


def worked(worktree: Path, name: str) -> str:
    """Write the file and commit it through fgraph, citing T-0001; the sha of that commit."""
    (worktree / name).write_text(f"{name}\n", encoding="utf-8")
    committed = fgraph(["commit", "T-0001", "--message", f"feat: {name}"], worktree, **GATED)
    assert committed.status == 0, committed.err
    return git(worktree, "rev-parse", "HEAD")


def complete(worktree: Path, task: str, sha: str) -> Outcome:
    """Complete the Task in the worktree at the commit."""
    return fgraph(["complete", task, "--commit", sha], worktree, **GATED)


def worktrees(cwd: Path) -> int:
    """The count of the worktrees git lists for the repository of cwd."""
    listed = git(cwd, "worktree", "list", "--porcelain").splitlines()
    return len([line for line in listed if line.startswith("worktree ")])


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


class TestATaskWhoseCheckHeldBeforeItsFirstWorkCommit:
    @pytest.fixture
    def held(self, tmp_path: Path) -> Refused:
        worktree = started_task(tmp_path, "true")
        first = worked(worktree, "work.txt")
        before = git(worktree, "rev-parse", "HEAD")
        return Refused(worktree, first, before, complete(worktree, "T-0001", first))

    def test_complete_exits_with_two_and_names_the_check_the_commit_and_the_way_out(
        self, held: Refused
    ) -> None:
        said = (
            f'fgraph: error: T-0001 cannot complete: its check "true" exits 0 before its first '
            f"work commit {held.first} -- nothing is written; {WAY_OUT}"
        )
        assert (held.refused.status, held.refused.err.splitlines()[-1:]) == (2, [said])

    def test_the_task_stays_started(self, held: Refused) -> None:
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], held.worktree, **GATED).out

    def test_nothing_is_written(self, held: Refused) -> None:
        assert git(held.worktree, "rev-parse", "HEAD") == held.before

    def test_no_worktree_is_left_beyond_the_checkout_and_the_lane(self, held: Refused) -> None:
        assert worktrees(held.worktree) == 2


def test_the_way_out_completes(tmp_path: Path) -> None:
    worktree = started_task(tmp_path, "true")
    first = worked(worktree, "work.txt")
    fgraph(["remove", "T-0001", "--reason", "its check cannot fail"], worktree, **GATED)
    add_guard = ["add", "task", "a guard", "--parent", "S-0001", "--output", "changed: work.txt"]
    fgraph([*add_guard, "--check", "true", "--guard"], worktree, **GATED)
    fgraph(["start", "T-0002"], worktree, **GATED)
    assert complete(worktree, "T-0002", first).status == 0


def test_a_guard_whose_check_held_completes(tmp_path: Path) -> None:
    worktree = started_task(tmp_path, "true", "--guard")
    first = worked(worktree, "work.txt")
    assert complete(worktree, "T-0001", first).status == 0


def test_a_check_green_at_its_first_work_commit_completes_at_a_later_one(tmp_path: Path) -> None:
    worktree = started_task(tmp_path, "test -f work.txt")
    worked(worktree, "work.txt")
    fgraph(["note", "T-0001", "--progress", "red: no work.txt"], worktree, **GATED)
    checkout = tmp_path / "project"
    (checkout / "main.txt").write_text("main\n", encoding="utf-8")
    git(checkout, "add", "main.txt")
    git(checkout, "commit", "--quiet", "--message", "chore: on main")
    git(worktree, "merge", "--no-edit", "main")
    second = worked(worktree, "more.txt")
    assert complete(worktree, "T-0001", second).status == 0


def test_a_work_commit_citing_no_task_runs_no_red_proof(tmp_path: Path) -> None:
    worktree = started_task(tmp_path, "true")
    (worktree / "work.txt").write_text("work\n", encoding="utf-8")
    git(worktree, "add", "work.txt")
    git(worktree, "commit", "--quiet", "--message", "feat: by hand")
    sha = git(worktree, "rev-parse", "HEAD")
    assert complete(worktree, "T-0001", sha).status == 0


def test_a_red_run_that_fails_as_it_should_writes_nothing_of_itself_or_of_its_check(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(tmp_path, "echo noisy; echo loud >&2; test -f work.txt")
    first = worked(worktree, "work.txt")
    capfd.readouterr()
    done = complete(worktree, "T-0001", first)
    seen = capfd.readouterr()
    assert (done.err, seen.out.count("noisy"), seen.err) == ("", 1, "loud\n")


def test_a_complete_that_succeeds_shows_only_the_run_on_the_worktree(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(tmp_path, "echo noisy; test -f work.txt")
    first = worked(worktree, "work.txt")
    capfd.readouterr()
    complete(worktree, "T-0001", first)
    assert capfd.readouterr().out == "noisy\n"


def test_a_refused_complete_shows_the_run_on_the_worktree_and_its_refusal_alone(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(tmp_path, "echo noisy; true")
    first = worked(worktree, "work.txt")
    capfd.readouterr()
    done = complete(worktree, "T-0001", first)
    assert (done.status, capfd.readouterr().out, "routine" in done.err) == (2, "noisy\n", False)
