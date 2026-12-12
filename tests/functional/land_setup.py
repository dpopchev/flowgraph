"""The setup the functional tests of the landing, show and agent criteria share.

The commands run on the fake of the port of git, tests/functional/fake_git.py; no git process is
started (F-0047#1). The gate and the install are the real ones where a test gives them.
"""

import re
from collections.abc import Sequence
from pathlib import Path
from typing import Unpack

from flowgraph.development.gate import run_gate
from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import PULL

UNCHECKED: Effects = {"run_check": lambda command, directory: 0}
EFFECTS: Effects = {"run_check": lambda command, directory: 0, "run_gate": run_gate}

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"
GATED_DEVELOPMENT = '[development]\nenabled = true\ngate = "true"\n'
INSTALLING = '[delivery]\ninstall = "true"\n'
PUSH = "[delivery]\npush = true\n"
LAND = ["land", "S-0001", "--message", "feat: land the first Story"]
LANDING = "feat: land S-0001"
STEP = re.compile(r"^\s+(\w+)\s+(yes|no|off)(?:\s\s(.*))?$")
AGENT = PULL.replace("developer", "agent")


def run(argv: list[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the fake git, the gate and the install really run."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **EFFECTS)


def steps(shown: str) -> dict[str, tuple[str, str]]:
    """The answer and the detail of each step the text lists under Done, by step."""
    lines = shown.split("Done\n")[1].splitlines()
    return {m[1]: (m[2], m[3] or "") for m in (STEP.fullmatch(line) for line in lines) if m}


def landed(repo: FakeGit, delivery: str) -> Path:
    """A checkout of main tracking an origin, a Story landed on it under that delivery.

    The commit that sets the configuration is pushed; the landing is not, so the origin is behind.
    """
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{GATED_DEVELOPMENT}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    run(ADD_STORY, checkout, repo)
    add_task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "S-0001.txt"]
    run([*add_task, "--check", "make test"], checkout, repo)
    started = run(["start", "S-0001"], checkout, repo).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    run(["start", "T-0001"], worktree, repo)
    (worktree / "S-0001.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work", "S-0001.txt")
    run(["complete", "T-0001", "--commit", done], worktree, repo)
    run(["land", "S-0001", "--message", LANDING], checkout, repo)
    return checkout


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, every check passing."""
    return fgraph_on_fake(argv, cwd, repo, record=False, **{**UNCHECKED, **effects})


def ready(tmp_path: Path, delivery: str, development: str = DEVELOPMENT) -> FakeGit:
    """The repository whose main tracks the origin, a started Story ready to land.

    The configuration, the development table and the delivery table, is committed and pushed
    before the Story starts, so main holds no commit its branch lacks and a fast-forward lands.
    The work of its one Task is committed on the worktree branch and the Task completed there.
    """
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{development}{delivery}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo)
    return repo


def under_agent(checkout: Path, repo: FakeGit) -> None:
    config = checkout / ".fgraph" / "config.toml"
    config.write_text(config.read_text("utf-8").replace(PULL, AGENT), encoding="utf-8")
    repo.commit_all(checkout, "chore: the agent approves", ".fgraph/config.toml")
    repo.track("main")
