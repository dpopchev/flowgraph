"""The criterion of U-0048: each pair of writes Q-0003 probed merges at sync and lands at land.

A pair is one write on main and one write in the worktree of a started work item, both on
distinct items of the record. For each pair a fresh git repository holds two Stories with a Task
each, the first started; the two writes are made, `fgraph sync` runs in the worktree, the Tasks
of the started Story are completed there at their commits, and `fgraph land` runs on main.
These are guards: the behavior holds today (docs/domain-model.md, Merges of the record), so each
passes on its first run. Run end to end through `run` on a real git repository in a temporary
directory, never a faked git; the identity of its commits comes from the environment and no git
config is read.
"""

import subprocess
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
DEVELOPMENT_ON = "[development]\nenabled = true\n"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@dataclass(frozen=True)
class Repo:
    """The checkout of main and the worktrees of the two Stories, started or to be started."""

    checkout: Path
    first: Path
    second: Path


@dataclass(frozen=True)
class Merge:
    """What `fgraph sync` in the worktree and `fgraph land` on main printed for one pair."""

    sync: Outcome
    land: Outcome


Write = Callable[[Repo], None]


@dataclass(frozen=True)
class Pair:
    """A write in the worktree of S-0001, a write on main, and the Tasks left to complete."""

    name: str
    in_worktree: Write
    on_main: Write
    remaining: tuple[str, ...]


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        now=lambda: NOW,
        open_git=open_git,
        load_config=read_config,
        run_check=lambda command, directory: 0,
    )
    return Outcome(status, "".join(out), "".join(err))


def made(argv: Sequence[str], cwd: Path) -> None:
    """Run the command in cwd and fail the setup loudly when it exits non-zero."""
    outcome = fgraph(argv, cwd)
    if outcome.status != 0:
        pytest.fail(f"fgraph {' '.join(argv)} in {cwd}: exit {outcome.status}: {outcome.err}")


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def story(number: int) -> list[str]:
    """The command that adds the Story of that title."""
    return ["add", "story", f"title {number}", *CRITERION]


def task(parent: str) -> list[str]:
    """The command that adds a Task with a check to that work item."""
    return [
        *("add", "task", "a task title", "--parent", parent),
        *("--output", f"{parent}.txt", "--check", "make test"),
    ]


def work(task_id: str, worktree: Path) -> None:
    """Start the Task in its worktree, commit a file of its work, complete it at that commit."""
    made(["start", task_id], worktree)
    output = f"{worktree.name[:6]}.txt"
    (worktree / output).write_text(f"the work of {task_id}\n", encoding="utf-8")
    git(worktree, "add", output)
    git(worktree, "commit", "--quiet", "--message", f"feat: do the work of {task_id}")
    made(["complete", task_id, "--commit", git(worktree, "rev-parse", "HEAD")], worktree)


def work_first(repo: Repo) -> None:
    """Start and complete T-0001 in the worktree of S-0001."""
    work("T-0001", repo.first)


def add_story_three(repo: Repo) -> None:
    """Add S-0003 on main."""
    made(story(3), repo.checkout)


def reorder(repo: Repo) -> None:
    """Add S-0003 on main and list it above S-0002."""
    made(story(3), repo.checkout)
    made(["reorder", "S-0003", "--before", "S-0002"], repo.checkout)


def note_other(repo: Repo) -> None:
    """Note a finding on S-0002 on main."""
    made(["note", "S-0002", "--finding", "found on main about the other item"], repo.checkout)


def add_task_in_worktree(repo: Repo) -> None:
    """Add a Task to S-0001 in its worktree."""
    made(task("S-0001"), repo.first)


def add_task_on_main(repo: Repo) -> None:
    """Add a Task to S-0002, in the Backlog, on main."""
    made(task("S-0002"), repo.checkout)


def amend_in_worktree(repo: Repo) -> None:
    """Amend S-0001 with a deviation in its worktree."""
    made(
        ["amend", "S-0001", "--description", "amended", "--deviation", "what changes"],
        repo.first,
    )


def add_term_and_note(repo: Repo) -> None:
    """Add a term, add a Feature and note a finding on it, on main."""
    made(["add", "term", "probe-term", "--means", "a term"], repo.checkout)
    made(["add", "feature", "feature one", "--criterion", "what the user sees"], repo.checkout)
    made(["note", "F-0001", "--finding", "found on main about the Feature"], repo.checkout)


def decide_in_worktree(repo: Repo) -> None:
    """Note a decision on S-0001 in its worktree."""
    made(["note", "S-0001", "--decision", "decided in the worktree"], repo.first)


def land_second(repo: Repo) -> None:
    """Start S-0002 on main, complete its Task in its worktree, land it on main."""
    made(["start", "S-0002"], repo.checkout)
    work("T-0002", repo.second)
    made(["land", "S-0002", "--message", "feat: land the second Story"], repo.checkout)


def start_second(repo: Repo) -> None:
    """Start S-0002, in the Backlog with one Task, on main."""
    made(["start", "S-0002"], repo.checkout)


def remove_second(repo: Repo) -> None:
    """Remove S-0002, in the Backlog, on main."""
    made(["remove", "S-0002", "--reason", "removed on main"], repo.checkout)


PAIRS = [
    Pair("a", work_first, add_story_three, ()),
    Pair("b", work_first, reorder, ()),
    Pair("c", work_first, note_other, ()),
    Pair("d", add_task_in_worktree, add_task_on_main, ("T-0001", "T-0003")),
    Pair("e", amend_in_worktree, add_term_and_note, ("T-0001",)),
    Pair("f", decide_in_worktree, land_second, ("T-0001",)),
    Pair("h1", work_first, start_second, ()),
    Pair("h2", work_first, remove_second, ()),
]


def build(root: Path) -> Repo:
    """The checkout of main in root with two Stories of a Task each, the first started."""
    checkout = root / "project"
    checkout.mkdir()
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (checkout / ".fgraph").mkdir()
    (checkout / ".fgraph" / "config.toml").write_text(DEVELOPMENT_ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    for argv in (story(1), story(2), task("S-0001"), task("S-0002"), ["start", "S-0001"]):
        made(argv, checkout)
    worktrees = root / "project.worktrees"
    return Repo(checkout, worktrees / "S-0001-title-1", worktrees / "S-0002-title-2")


def merge(pair: Pair, root: Path) -> Merge:
    """Make the pair of writes, then sync in the worktree of S-0001 and land it on main."""
    repo = build(root)
    pair.in_worktree(repo)
    pair.on_main(repo)
    synced = fgraph(["sync"], repo.first)
    for task_id in pair.remaining:
        work(task_id, repo.first)
    landed = fgraph(["land", "S-0001", "--message", "feat: land the first Story"], repo.checkout)
    return Merge(synced, landed)


@pytest.fixture(scope="module", params=PAIRS, ids=[pair.name for pair in PAIRS])
def merged(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[Merge]:
    """The sync and the land of one pair, made once in a fresh repository."""
    root = tmp_path_factory.mktemp(f"pair-{request.param.name}")
    empty = root / "gitconfig"
    empty.touch()
    with pytest.MonkeyPatch.context() as patch:
        for name, value in IDENTITY.items():
            patch.setenv(name, value)
        patch.setenv("GIT_CONFIG_GLOBAL", str(empty))
        patch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        yield merge(request.param, root)


class TestPairsOfWritesMerge:
    def test_sync_in_the_worktree_exits_0(self, merged: Merge) -> None:
        assert merged.sync.status == 0, merged.sync.err

    def test_land_on_main_exits_0(self, merged: Merge) -> None:
        assert merged.land.status == 0, merged.land.err
