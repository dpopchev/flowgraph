"""A Spike of options landed with an answer that is none of its options is refused before its merge.

Run end to end through `run` on the fake git of tests/functional/fake_git.py with the development
on, a gate and a started Spike of options whose one Task is completed.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

LEAF = "Q-0001-which-way"
MESSAGE = ["--message", "feat: land Q-0001"]
DECISION = ["--decision", "take one file"]
REFUSAL = 'Q-0001 is completed with one of its options as its answer: "one file", "one table"'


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
    spike = ["add", "spike", "Which way", "--option", "one file", "--option", "one table"]
    spike += ["--measure", "m", "--description", "falsified by: x\nbudget: one run"]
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


def test_the_land_with_an_answer_that_is_no_option_exits_2_and_leaves_the_spike_open(
    tmp_path: Path,
) -> None:
    repo, path = repository(tmp_path)
    refused = cli(repo, "land", "Q-0001", *MESSAGE, *DECISION, "--answer", "maybe", cwd=path)
    shown = cli(repo, "show", "Q-0001", cwd=path).out
    last = (refused.out + refused.err).splitlines()[-1].split("error: ")[-1]
    assert (refused.status, last, "in-progress" in shown) == (2, REFUSAL, True)


def test_the_land_with_one_of_its_options_completes_it_with_that_answer(tmp_path: Path) -> None:
    repo, path = repository(tmp_path)
    cli(repo, "land", "Q-0001", *MESSAGE, *DECISION, "--answer", "maybe", cwd=path)
    landed = cli(repo, "land", "Q-0001", *MESSAGE, *DECISION, "--answer", "one file", cwd=path)
    knowledge = cli(repo, "knowledge", cwd=path).out
    assert (landed.status, landed.out.startswith("landed Q-0001 at "), "one file" in knowledge) == (
        0,
        True,
        True,
    )
