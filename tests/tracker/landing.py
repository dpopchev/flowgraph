"""The shared setup of the landing tests: a checkout of main pushed to the fake tracker, ready.

The functions run the command on the fake of the port of git, tests/functional/fake_git.py, and the
fake of the port of the tracker, tests/tracker/pushed.py; no socket is opened.
"""

from collections.abc import Sequence
from pathlib import Path

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

TITLE = "Raise the Stories fgraph lists from 0 to 1"
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", TITLE, *CRITERION]
ADD_TASK = [
    *("add", "task", "a task title", "--parent", "S-0001"),
    *("--output", "work.txt", "--check", "make test"),
]
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
DEVELOPMENT = "[development]\nenabled = true\n"
PULL = 'merge = "pull-request"\napprover = "developer"\n'
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
# What a landing of a record with no development.gate writes on its error output.
UNCHECKED_WARNING = (
    "fgraph: warning: nothing was checked:"
    " gate: off -- fgraph config set development.gate COMMAND\n"
)
LAND = ["land", "S-0001"]
URL = "https://dev.azure.com/org/Proj/_git/project/pullrequest/1"
OPENED = (
    f"pushed {BRANCH} to origin\n"
    f"opened its pull request: {URL}\n"
    "S-0001 is not completed: it waits for the merge of its pull request"
    " -- run fgraph land S-0001 again once it is merged\n"
)


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git and the fake tracker, the configuration read."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
    )


def pushed(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Path:
    """The checkout of main tracking the origin, a started Story ready to land, pushed to the
    tracker as AB#1, with the merge through a pull request and the developer approving.

    The token file is outside the checkout; every commit of main is on the origin.
    """
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text(DEVELOPMENT, encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")
    repo.track("main")
    for argv in (ADD_STORY, ADD_TASK):
        fgraph(argv, checkout, repo, tracker)
    config.write_text(f"{DEVELOPMENT}{PULL}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: map the tracker", ".fgraph/config.toml")
    for argv in (["tracker", "push"], ["start", "S-0001"]):
        fgraph(argv, checkout, repo, tracker)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo, tracker)
    (worktree / "work.txt").write_text("the work of the Task\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work of the Task", "work.txt")
    fgraph(["complete", "T-0001", "--commit", done], worktree, repo, tracker)
    repo.track("main")
    return checkout
