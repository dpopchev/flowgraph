"""A record on the fake of git with the development on, F-0001 and S-0001 started, the tracker set.

The Story S-0001 is started with its Feature, so its branch wi/S-0001-first is checked out in a
worktree of its own, where its Tasks are written. Every command runs through the fake of the port
of git and the fake tracker of tests/tracker/pushed.py; no git process and no socket is opened.
"""

from pathlib import Path

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import AT, CRITERION, MAPPING, FakeTracker, token_line

PUSH = ["tracker", "push"]
LEAF = "S-0001-first"
BRANCH = f"wi/{LEAF}"
ITEM_FILE = ".fgraph/items/S-0001.toml"
SETUP = (
    ["add", "feature", "A feature", "--criterion", "a criterion"],
    ["add", "story", "first", "--parent", "F-0001", "--realizes", "1", *CRITERION],
    ["add", "task", "A task", "--parent", "S-0001", "--output", "work.txt", "--check", "true"],
    ["start", "F-0001"],
)


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git, the configuration read, the tracker given."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        AT,
        load_config=read_config,
        open_tracker=tracker.open,
        run_check=lambda command, directory: 0,
    )


def started(tmp_path: Path) -> FakeGit:
    """The repository at tmp_path / "project", F-0001 and S-0001 started, nothing pushed yet.

    The configuration, committed on main before the first add, turns the development on and
    maps the tracker, its token in a file outside the checkout. The folder local/ is ignored, as
    a repository of fgraph ignores it: the snapshot of a pull is kept there.
    """
    repo = FakeGit(tmp_path / "project")
    repo.ignore("local/")
    record = repo.checkout / ".fgraph"
    record.mkdir()
    development = "[development]\nenabled = true\n"
    (record / "config.toml").write_text(
        development + MAPPING + token_line(tmp_path), encoding="utf-8"
    )
    repo.commit_all(repo.checkout, "chore: map the tracker")
    for argv in SETUP:
        run(list(argv), repo.checkout, repo, FakeTracker())
    return repo


def worktree(repo: FakeGit) -> Path:
    """The worktree the branch of S-0001 is checked out in."""
    return repo.checkout.parent / "project.worktrees" / LEAF
