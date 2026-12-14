"""The criterion of B-0183: a guard Task of a Spike is not locked out by a slash word of its brief.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1). The steps of the Bug: a guard Task whose output holds `wi/`, a
progress note, a commit of the record alone, the refusal naming the word, the amend, the completion.
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate}

ON = "[development]\nenabled = true\n"
WORKTREE = Path("project.worktrees") / "Q-0001-settle-the-probe"
ADD_SPIKE = [
    *("add", "spike", "Settle the probe"),
    *("--hypothesis", "if the probe runs, then the answer is yes"),
    *("--description", "falsified by: the probe fails\nbudget: one run"),
]
OUTPUT = "a progress note on Q-0001 that opens with its answer"
WARNING = (
    "fgraph: warning: T-0001 is a guard Task of a Spike whose brief reads as paths: wi/;"
    " fgraph complete asks its commit to change one of them: write the brief without them\n"
)
REFUSAL = (
    "fgraph: error: T-0001 cannot complete: the commit {sha} changes none of the files its brief"
    " names; its brief reads as paths: wi/"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, given the gate effects."""
    return fgraph_on_fake(argv, cwd, repo, **GATED)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def turned_on(repo: FakeGit) -> Path:
    """The checkout of the repository with a record whose development is on."""
    checkout = repo.checkout
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    return checkout


def add_guard(checkout: Path, repo: FakeGit, output: str) -> Outcome:
    """The add of T-0001, a guard Task of the Spike Q-0001, with the output given."""
    fgraph(ADD_SPIKE, checkout, repo)
    argv = ["add", "task", "Write the progress note of the probe", "--parent", "Q-0001"]
    return fgraph([*argv, "--output", output, "--check", "true", "--guard"], checkout, repo)


def started(repo: FakeGit, output: str) -> tuple[Path, str]:
    """The worktree of the started Spike with T-0001 started, and the sha of its note commit."""
    checkout = turned_on(repo)
    add_guard(checkout, repo, output)
    fgraph(["start", "Q-0001"], checkout, repo)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    fgraph(["note", "Q-0001", "--progress", "Proposed answer: x"], worktree, repo)
    return worktree, repo.head(worktree).sha


def complete(where: Path, repo: FakeGit, sha: str) -> Outcome:
    """Complete T-0001 in where at the commit given."""
    return fgraph(["complete", "T-0001", "--commit", sha], where, repo)


@pytest.mark.xfail(strict=True, reason="B-0183: the add does not warn of a path word")
def test_the_add_of_a_spike_guard_warns_of_the_path_word(repo: FakeGit) -> None:
    added = add_guard(turned_on(repo), repo, f"{OUTPUT}, written in wi/")
    assert (added.status, added.out, added.err) == (0, "added T-0001 to Q-0001\n", WARNING)


@pytest.mark.xfail(strict=True, reason="B-0183: the refusal does not name the words read")
def test_complete_at_a_record_commit_is_refused_naming_the_words(repo: FakeGit) -> None:
    worktree, sha = started(repo, f"{OUTPUT}, written in wi/")
    refused = complete(worktree, repo, sha)
    assert (refused.status, refused.err.splitlines()[-1:]) == (2, [REFUSAL.format(sha=sha)])


@pytest.mark.xfail(strict=True, reason="B-0183: a started Task takes no output")
def test_a_spike_guard_amended_then_completed(repo: FakeGit) -> None:
    worktree, sha = started(repo, f"{OUTPUT}, written in wi/")
    complete(worktree, repo, sha)
    amend = ["amend", "T-0001", "--output", OUTPUT, "--deviation", "the output drops the word"]
    amended = fgraph(amend, worktree, repo)
    done = complete(worktree, repo, sha)
    assert (amended.status, amended.out, done.status) == (0, "amended T-0001 of Q-0001\n", 0)


def test_the_add_of_a_story_guard_naming_a_test_file_does_not_warn(repo: FakeGit) -> None:
    checkout = turned_on(repo)
    fgraph(
        ["add", "story", "a title", "--given", "a state", "--when", "a act", "--then", "b"],
        checkout,
        repo,
    )
    argv = ["add", "task", "Keep a test red", "--parent", "S-0001", "--check", "true", "--guard"]
    added = fgraph([*argv, "--output", "tests/functional/test_x.py"], checkout, repo)
    assert (added.status, added.err) == (0, "")
