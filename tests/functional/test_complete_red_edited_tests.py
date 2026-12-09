"""The criterion of B-0122: a Task whose one commit edits an existing test and its source completes.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py. The
parent holds the old test text and the old source, so its check is green there; the red proof
runs the check on the test files of the Task's commit over the source of the parent, which fails.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

import pytest

from flowgraph.cli import run_gate, run_quiet
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

GATED: Effects = {"run_gate": run_gate, "run_check": run_gate, "run_red": run_quiet}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
CHECK = 'test "$(cat tests/expected.txt)" = "$(cat src/printed.txt)"'


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


def test_a_task_editing_a_test_and_its_source_in_one_commit_completes(tmp_path: Path) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    (checkout / ".fgraph").mkdir(parents=True)
    (checkout / ".fgraph" / "config.toml").write_text(
        "[development]\nenabled = true\n", encoding="utf-8"
    )
    for name in ("tests/expected.txt", "src/printed.txt"):
        (checkout / name).parent.mkdir(exist_ok=True)
        (checkout / name).write_text("old\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: old test and old source")
    output = "changed: tests/expected.txt src/printed.txt"
    add_task = ["add", "task", "a title", "--parent", "S-0001", "--output", output]
    for argv in (ADD_STORY, [*add_task, "--check", CHECK], ["start", "S-0001"]):
        fgraph(argv, checkout, repo, **GATED)
    worktree = checkout.parent / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, **GATED)
    for name in ("tests/expected.txt", "src/printed.txt"):
        (worktree / name).write_text("new\n", encoding="utf-8")
    commit = ["commit", "T-0001", "--message", "feat: edit both"]
    committed = fgraph(commit, worktree, repo, **GATED)
    assert committed.status == 0, committed.err
    done = fgraph(
        ["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo, **GATED
    )
    assert (done.status, done.err) == (0, "")
