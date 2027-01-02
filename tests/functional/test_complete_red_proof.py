"""The criterion of B-0047: a Task whose check held before its first work commit is not completed.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The Task is started, worked on through fgraph commit and completed
in the worktree of its Story. Before is the parent of the first commit on the branch whose subject
cites the Task, so record commits and merges of main do not move it; where no commit cites the
Task, before is the parent of the commit given. The way out is to make the Task a guard: by
fgraph amend --guard once started (B-0280), or added with --guard.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate, run_quiet
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate, "run_red": run_quiet}

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
ADD_STORY = ["add", "story", TITLE, *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
ON = "[development]\nenabled = true\n"
WAY_OUT = "if it is a guard, fgraph amend T-0001 --guard --deviation TEXT"


@dataclass(frozen=True)
class Refused:
    """A complete of T-0001 at its first work commit: the worktree, that commit, HEAD and it."""

    worktree: Path
    first: str
    before: str
    refused: Outcome


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(repo: FakeGit, check: str, *extra: str) -> Path:
    """The worktree of a started Story that holds T-0001, started, whose check is the command."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    add_task = ["add", "task", "a title", "--parent", "S-0001"]
    add_task += ["--output", "changed: work.txt more.txt", "--check", check, *extra]
    for argv in (ADD_STORY, add_task, ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = repo.checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    return worktree


def worked(worktree: Path, repo: FakeGit, name: str) -> str:
    """Write the file and commit it through fgraph, citing T-0001; the sha of that commit."""
    (worktree / name).write_text(f"{name}\n", encoding="utf-8")
    committed = fgraph(["commit", "T-0001", "--message", f"feat: {name}"], worktree, repo, **GATED)
    assert committed.status == 0, committed.err
    return repo.head(worktree).sha


def complete(worktree: Path, repo: FakeGit, task: str, sha: str) -> Outcome:
    """Complete the Task in the worktree at the commit."""
    return fgraph(["complete", task, "--commit", sha], worktree, repo, **GATED)


class TestATaskWhoseCheckHeldBeforeItsFirstWorkCommit:
    @pytest.fixture
    def held(self, repo: FakeGit) -> Refused:
        worktree = started_task(repo, "true")
        first = worked(worktree, repo, "work.txt")
        before = repo.head(worktree).sha
        return Refused(worktree, first, before, complete(worktree, repo, "T-0001", first))

    def test_complete_exits_with_two_and_names_the_check_the_commit_and_the_way_out(
        self, held: Refused
    ) -> None:
        said = (
            f'fgraph: error: T-0001 cannot complete: its check "true" exits 0 before its first '
            f"work commit {held.first} -- nothing is written; {WAY_OUT}"
        )
        assert (held.refused.status, held.refused.err.splitlines()[-1:]) == (2, [said])

    def test_the_task_stays_started(self, held: Refused, repo: FakeGit) -> None:
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], held.worktree, repo, **GATED).out

    def test_nothing_is_written(self, held: Refused, repo: FakeGit) -> None:
        assert repo.head(held.worktree).sha == held.before

    def test_no_worktree_is_left_beyond_the_checkout_and_the_lane(
        self, repo: FakeGit, held: Refused
    ) -> None:
        assert len(repo.worktrees) == 2


def test_the_way_out_completes(repo: FakeGit) -> None:
    worktree = started_task(repo, "true")
    first = worked(worktree, repo, "work.txt")
    fgraph(["remove", "T-0001", "--reason", "its check cannot fail"], worktree, repo, **GATED)
    add_guard = ["add", "task", "a guard", "--parent", "S-0001", "--output", "changed: work.txt"]
    fgraph([*add_guard, "--check", "true", "--guard"], worktree, repo, **GATED)
    fgraph(["start", "T-0002"], worktree, repo, **GATED)
    assert complete(worktree, repo, "T-0002", first).status == 0


@dataclass(frozen=True)
class Amended:
    """The recipe of B-0280 on T-0002: the commit given, the refusal, the amend and the complete."""

    worktree: Path
    sha: str
    refused: Outcome
    amended: Outcome
    done: Outcome


class TestTheGuardOfAStartedTaskThatChangesATestFileAlone:
    @pytest.fixture
    def amended(self, repo: FakeGit) -> Amended:
        checkout = repo.checkout
        gate = "cmp src/answer.txt tests/expected.txt"
        for name, text in (
            ("src/answer.txt", "one\n"),
            ("tests/expected.txt", "one\n"),
            (".fgraph/config.toml", f'{ON}gate = "{gate}"\n'),
        ):
            path = checkout / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        repo.commit_all(checkout, "chore: a source file and the test file that reads it")
        add = ["add", "task", "a title", "--parent", "S-0001", "--output"]
        source = [*add, "src/answer.txt says two", "--check", "grep -q two src/answer.txt"]
        source += ["--description", "changes src/answer.txt"]
        test = [*add, "tests/expected.txt holds the answer", "--check", gate]
        test += ["--description", "changes tests/expected.txt; the gate may need src/answer.txt"]
        for argv in (ADD_STORY, source, test, ["start", "S-0001"]):
            fgraph(argv, checkout, repo, **GATED)
        worktree = checkout.parent / WORKTREE
        fgraph(["start", "T-0001"], worktree, repo, **GATED)
        (worktree / "src/answer.txt").write_text("two\n", encoding="utf-8")
        fgraph(["commit", "T-0001", "--message", "feat: two"], worktree, repo, **GATED)
        complete(worktree, repo, "T-0001", repo.head(worktree).sha)
        fgraph(["start", "T-0002"], worktree, repo, **GATED)
        (worktree / "tests/expected.txt").write_text("two\n", encoding="utf-8")
        fgraph(["commit", "T-0002", "--message", "test: two"], worktree, repo, **GATED)
        sha = repo.head(worktree).sha
        refused = complete(worktree, repo, "T-0002", sha)
        amend = ["amend", "T-0002", "--guard", "--deviation", "its check cannot show red"]
        said = fgraph(amend, worktree, repo, **GATED)
        return Amended(worktree, sha, refused, said, complete(worktree, repo, "T-0002", sha))

    def test_guard_of_a_started_task_completes_once_amended(self, amended: Amended) -> None:
        assert (amended.refused.status, amended.amended.out, amended.done.out) == (
            2,
            "amended T-0002 of S-0001\n",
            f"completed T-0002 of S-0001 at {amended.sha}\n",
        )

    def test_guard_of_a_started_task_is_listed_with_its_deviation(
        self, amended: Amended, repo: FakeGit
    ) -> None:
        task = fgraph(["show", "T-0002"], amended.worktree, repo, **GATED).out
        story = fgraph(["show", "S-0001"], amended.worktree, repo, **GATED).out
        assert (
            ["guard", "yes"] in [line.split() for line in task.splitlines()],
            "its check cannot show red" in story,
        ) == (True, True)


def test_a_guard_whose_check_held_completes(repo: FakeGit) -> None:
    worktree = started_task(repo, "true", "--guard")
    first = worked(worktree, repo, "work.txt")
    assert complete(worktree, repo, "T-0001", first).status == 0


def test_a_check_green_at_its_first_work_commit_completes_at_a_later_one(repo: FakeGit) -> None:
    worktree = started_task(repo, "test -f work.txt")
    worked(worktree, repo, "work.txt")
    fgraph(["note", "T-0001", "--progress", "red: no work.txt"], worktree, repo, **GATED)
    checkout = repo.checkout
    (checkout / "main.txt").write_text("main\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: on main", "main.txt")
    repo.merge_branch(worktree, "main", "Merge branch 'main'")
    second = worked(worktree, repo, "more.txt")
    assert complete(worktree, repo, "T-0001", second).status == 0


def test_a_plain_git_commit_whose_check_held_is_refused(repo: FakeGit) -> None:
    worktree = started_task(repo, "true")
    (worktree / "work.txt").write_text("work\n", encoding="utf-8")
    sha = repo.commit_all(worktree, "feat: by hand", "work.txt")
    said = (
        f'fgraph: error: T-0001 cannot complete: its check "true" exits 0 before its first '
        f"work commit {sha} -- nothing is written; {WAY_OUT}"
    )
    done = complete(worktree, repo, "T-0001", sha)
    assert (done.status, done.err.splitlines()[-1:]) == (2, [said])


def test_a_plain_git_commit_whose_check_failed_completes(repo: FakeGit) -> None:
    worktree = started_task(repo, "test -f work.txt")
    (worktree / "work.txt").write_text("work\n", encoding="utf-8")
    sha = repo.commit_all(worktree, "feat: by hand", "work.txt")
    assert complete(worktree, repo, "T-0001", sha).status == 0


def test_a_red_run_that_fails_as_it_should_writes_nothing_of_itself_or_of_its_check(
    repo: FakeGit, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(repo, "echo noisy; echo loud >&2; test -f work.txt")
    first = worked(worktree, repo, "work.txt")
    capfd.readouterr()
    done = complete(worktree, repo, "T-0001", first)
    seen = capfd.readouterr()
    assert (done.err, seen.out.count("noisy"), seen.err) == ("", 1, "loud\n")


def test_a_complete_that_succeeds_shows_only_the_run_on_the_worktree(
    repo: FakeGit, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(repo, "echo noisy; test -f work.txt")
    first = worked(worktree, repo, "work.txt")
    capfd.readouterr()
    complete(worktree, repo, "T-0001", first)
    assert capfd.readouterr().out == "noisy\n"


def test_a_refused_complete_shows_the_run_on_the_worktree_and_its_refusal_alone(
    repo: FakeGit, capfd: pytest.CaptureFixture[str]
) -> None:
    worktree = started_task(repo, "echo noisy; true")
    first = worked(worktree, repo, "work.txt")
    capfd.readouterr()
    done = complete(worktree, repo, "T-0001", first)
    assert (done.status, capfd.readouterr().out, "routine" in done.err) == (2, "noisy\n", False)
