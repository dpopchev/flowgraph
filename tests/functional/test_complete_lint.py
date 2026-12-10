"""The criterion of the lint of a completion: a Task is completed only if its files pass the lint.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; the
lint is a real shell command run in the worktree. With the development on and development.lint
set, `fgraph complete` of a Task runs it with the files of the commit appended and refuses the
completion while it exits non-zero (B-0127).
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TITLE = "Raise the Stories fgraph lists from 0 to 1"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
# A lint that says the files it is given, then exits with the status in its first word.
SAYS = "sh -c 'echo \"$@\"; exit 3' --"
ON = '[development]\nenabled = true\nlint = "' + SAYS.replace('"', '\\"') + '"\n'
UNSET = "[development]\nenabled = true\n"
PASSING = '[development]\nenabled = true\nlint = "true"\n'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def started_task(repo: FakeGit, config: str, output: str = "changed: a.py and docs/n.md") -> Path:
    """The worktree of a started Story that holds T-0001, started, under that configuration."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(config, encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    task = [
        "add",
        "task",
        "a title",
        "--parent",
        "S-0001",
        "--output",
        output,
    ]
    for argv in (
        ["add", "story", TITLE, *CRITERION],
        [*task, "--check", "true"],
        ["start", "S-0001"],
    ):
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


def complete(where: Path, repo: FakeGit, sha: str) -> Outcome:
    """Complete T-0001 in where at the commit given."""
    return fgraph(["complete", "T-0001", "--commit", sha], where, repo, **GATED)


class TestATaskWhoseFilesFailTheLint:
    @pytest.fixture
    def worktree(self, repo: FakeGit) -> Path:
        return started_task(repo, ON)

    @pytest.fixture
    def sha(self, worktree: Path, repo: FakeGit) -> str:
        return committed(worktree, repo, "a.py", "docs/n.md")

    def test_complete_exits_with_two_naming_the_task_the_command_and_the_status(
        self, worktree: Path, sha: str, repo: FakeGit
    ) -> None:
        refused = complete(worktree, repo, sha)
        said = (
            "fgraph: error: T-0001 cannot complete: development.lint = "
            + f"{ON.split('lint = ')[1].strip()} exited with status 3"
        )
        assert (refused.status, refused.err.splitlines()[1]) == (2, said)

    def test_the_files_the_commit_changed_are_given_to_the_lint_as_arguments(
        self, worktree: Path, sha: str, repo: FakeGit
    ) -> None:
        assert complete(worktree, repo, sha).err.splitlines()[-1] == "a.py docs/n.md"

    def test_the_task_stays_started(self, worktree: Path, sha: str, repo: FakeGit) -> None:
        complete(worktree, repo, sha)
        assert f"  S-0001  0/1 T  {TITLE}\n" in fgraph(["status"], worktree, repo, **GATED).out


def test_a_task_whose_files_pass_the_lint_is_completed_in_silence(repo: FakeGit) -> None:
    worktree = started_task(repo, PASSING)
    sha = committed(worktree, repo, "a.py", "docs/n.md")
    done = complete(worktree, repo, sha)
    assert (done.status, done.out, done.err) == (0, f"completed T-0001 of S-0001 at {sha}\n", "")


def test_a_record_with_no_lint_completes_a_task_without_running_one(repo: FakeGit) -> None:
    worktree = started_task(repo, UNSET)
    sha = committed(worktree, repo, "a.py", "docs/n.md")
    assert complete(worktree, repo, sha).status == 0


def test_a_commit_of_the_record_alone_runs_no_lint(repo: FakeGit) -> None:
    worktree = started_task(repo, ON, "an output")
    sha = repo.head(worktree).sha
    assert complete(worktree, repo, sha).status == 0
