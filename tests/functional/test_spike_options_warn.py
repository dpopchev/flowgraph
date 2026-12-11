"""Until S-0259 lands, a Spike of options is completed with the word given and warns of it.

Run end to end through `run` on the fake git of tests/functional/fake_git.py with the development
on, a gate and a started Spike of options whose one Task is completed.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_fake, runs
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LEAF = "Q-0001-which-way"
WARNING = (
    "[WARN] not implemented yet: the refusal of an answer that is none of the options of a Spike"
)
ANSWERED = ["--decision", "take neither", "--answer", "neither"]


def effects(repo: FakeGit) -> Effects:
    """The configuration read, every gate and check passing, and the fake git."""
    return {
        "open_git": repo.open_git,
        "load_config": read_config,
        "run_gate": lambda command, directory: 0,
        "run_check": lambda command, directory: 0,
    }


def cli(repo: FakeGit, *argv: str, cwd: Path) -> Outcome:
    """Run fgraph in cwd on the fake git of the repository."""
    return fgraph_on_fake(argv, cwd, repo, **effects(repo))


def repository(base: Path) -> tuple[FakeGit, Path]:
    """A started Spike of options whose one Task is completed; the repository and its checkout."""
    repo = FakeGit(base / "project")
    path = repo.checkout
    (path / ".fgraph").mkdir()
    config = '[development]\nenabled = true\ngate = "echo gated"\napprover = "agent"\n'
    (path / ".fgraph" / "config.toml").write_text(config, "utf-8")
    repo.commit_all(path, "chore: turn the development on")
    spike = ["add", "spike", "Which way", "--option", "one", "--option", "two", "--measure", "m"]
    task = ["add", "task", "a task title", "--parent", "Q-0001"]
    task += ["--output", "changed: work.txt", "--check", "test -f work.txt"]
    worktree = path.parent / f"{path.name}.worktrees" / LEAF
    for argv in (spike, task, ["start", "Q-0001"]):
        assert cli(repo, *argv, cwd=path).status == 0
    assert cli(repo, "start", "T-0001", cwd=worktree).status == 0
    (worktree / "work.txt").write_text("the work of T-0001\n", "utf-8")
    sha = repo.commit_all(worktree, "feat: the work of T-0001")
    assert cli(repo, "complete", "T-0001", "--commit", sha, cwd=worktree).status == 0
    return repo, path


def test_the_land_of_a_spike_of_options_warns_after_its_landed_line(tmp_path: Path) -> None:
    repo, path = repository(tmp_path)
    landed = cli(repo, "land", "Q-0001", "--message", "feat: land Q-0001", *ANSWERED, cwd=path)
    first, *after = landed.out.splitlines()
    assert (landed.status, first.startswith("landed Q-0001 at "), after) == (0, True, [WARNING])


def test_the_complete_of_a_spike_of_options_warns_after_its_completed_line(
    tmp_path: Path,
) -> None:
    """With the development off, where a work item is completed by fgraph complete."""
    completed = runs(
        tmp_path,
        ["add", "spike", "Which way", "--option", "one", "--option", "two", "--measure", "m"],
        ["add", "task", "a task title", "--parent", "Q-0001", "--output", "changed: work.txt"],
        ["start", "Q-0001"],
        ["start", "T-0001"],
        ["complete", "T-0001", "--commit", "abc1234"],
        ["complete", "Q-0001", "--commit", "def5678", *ANSWERED],
    )
    assert (completed.status, completed.out) == (0, f"completed Q-0001 at def5678\n{WARNING}\n")
