"""The setup the functional tests of S-0320 share: a Risk with a Task, on a fake git.

The commands run on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1). Each builder returns the checkout of main.
"""

from collections.abc import Sequence
from pathlib import Path

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

ON = "[development]\nenabled = true\ndriver = 'agent'\n"
RISK = ["add", "risk", "The cache goes stale", "--trigger", "a stale read", "--impact", "wrong"]
STORY = ["add", "story", "A story", "--given", "g", "--when", "w", "--then", "t"]
BRANCH = "wi/R-0001-the-cache-goes-stale"
WORKTREE = "R-0001-the-cache-goes-stale"
LAND = ["land", "R-0001", "--answer", "mitigated", "--decision", "keyed", "--message", "feat: x"]


def task(parent: str, title: str = "Write the key", output: str = "key.txt") -> list[str]:
    """The command that adds a Task with a check to the item of that id."""
    return ["add", "task", title, "--parent", parent, "--output", output, "--check", "make"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, run_check=lambda command, directory: 0)


def runs(cwd: Path, repo: FakeGit, *argvs: Sequence[str]) -> Outcome:
    """Run each command in turn; the outcome of the last."""
    return [fgraph(argv, cwd, repo) for argv in argvs][-1]


def last(outcome: Outcome) -> str:
    """The last line of the error output; empty for none."""
    return outcome.err.splitlines()[-1] if outcome.err else ""


def worktree_of(checkout: Path, name: str = WORKTREE) -> Path:
    """The worktree of the work item whose branch is named, beside the checkout of main."""
    return checkout.parent / "project.worktrees" / name


def plan(repo: FakeGit) -> Path:
    """The checkout of main, the development on, a Risk of complexity low with one Task."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text(ON, encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")
    added = runs(repo.checkout, repo, [*RISK, "--complexity", "low"], task("R-0001"))
    assert (added.status, added.err) == (0, "")
    return repo.checkout


def begin(planned: Path, repo: FakeGit) -> Path:
    """The checkout of main, R-0001 started, its Task started and its work committed."""
    fgraph(["start", "R-0001"], planned, repo)
    worktree = worktree_of(planned)
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "key.txt").write_text("the key\n", encoding="utf-8")
    repo.commit_all(worktree, "feat: write the key", "key.txt")
    return planned


def finish(started: Path, repo: FakeGit) -> Path:
    """The checkout of main, every Task of the started R-0001 completed on its branch."""
    worktree = worktree_of(started)
    fgraph(["complete", "T-0001", "--commit", repo.head(worktree).sha], worktree, repo)
    return started
