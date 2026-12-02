"""The criterion of S-0166: two fgraph add task run at one time in two worktrees get an id each.

Run end to end through `run` on a real git repository in a temporary directory with the
development on, never a faked git; the identity of its commits comes from the environment and no
git config is read. The record holds two started Stories, each with its worktree and one Task.
The second add runs inside the first, after the first has read the ids taken and before it
writes: two adds at one time, the same on every run.
"""

import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run
from flowgraph.record.lock import lock_files
from flowgraph.record.store import OpenStore, Store

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0166: two worktrees give two Tasks one id")
START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ON = "[development]\nenabled = true\n"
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


def fgraph(argv: Sequence[str], cwd: Path, open_store: OpenStore = open_files) -> Outcome:
    """Run the command at START in cwd, whose record is `.fgraph/`, on the store given, locked."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_store,
        open_git=open_git,
        load_config=read_config,
        now=lambda: START,
        lock_record=partial(lock_files, wait=lambda _: None),
    )
    return Outcome(status, "".join(out), "".join(err))


def racing(cwd: Path, inner: Sequence[str], kept: list[Outcome]) -> OpenStore:
    """The store of the record whose first save runs the inner command whole, kept, then saves."""

    def before[Saved](save: Callable[[Saved], None]) -> Callable[[Saved], None]:
        def saved(value: Saved) -> None:
            if not kept:
                kept.append(fgraph(inner, cwd))
            save(value)

        return saved

    def open_store(record: Path) -> Store:
        store = open_files(record)
        features = replace(store.features, save_feature=before(store.features.save_feature))
        return replace(store, save_work_item=before(store.save_work_item), features=features)

    return open_store


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def add_task(title: str, parent: str) -> list[str]:
    """The command that adds a Task of that title to that Story."""
    return ["add", "task", title, "--parent", parent, "--output", "o", "--check", "true"]


@dataclass(frozen=True)
class Worktrees:
    """The two started Stories: the worktree of S-0001 and the worktree of S-0002."""

    first: Path
    second: Path


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def worktrees(tmp_path: Path) -> Worktrees:
    """Two Stories each with one Task, both started, on a repository with the development on."""
    checkout = tmp_path / "project"
    record = checkout / ".fgraph"
    record.mkdir(parents=True)
    git(checkout, "init", "--quiet", "--initial-branch", "main")
    (record / "config.toml").write_text(ON, encoding="utf-8")
    git(checkout, "add", ".fgraph/config.toml")
    git(checkout, "commit", "--quiet", "--message", "chore: turn the development on")
    for number, title in ((1, "story one"), (2, "story two")):
        fgraph(["add", "story", title, *CRITERION], checkout)
        fgraph(add_task(f"seed {number}", f"S-000{number}"), checkout)
    for number in (1, 2):
        fgraph(["start", f"S-000{number}"], checkout)
    (first,) = (tmp_path / "project.worktrees").glob("S-0001-*")
    (second,) = (tmp_path / "project.worktrees").glob("S-0002-*")
    return Worktrees(first, second)


@dataclass(frozen=True)
class Raced:
    """The two adds run at one time: the outer in the first worktree, the inner in the second."""

    outer: Outcome
    inner: Outcome
    worktrees: Worktrees


@pytest.fixture
def raced(worktrees: Worktrees) -> Raced:
    kept: list[Outcome] = []
    inner = add_task("the second", "S-0002")
    outer = fgraph(
        add_task("the first", "S-0001"), worktrees.first, racing(worktrees.second, inner, kept)
    )
    return Raced(outer, kept[0], worktrees)


def printed(outcome: Outcome) -> str:
    """The Task id the output of an add names, or an empty text when it printed none."""
    words = outcome.out.split()
    return words[1] if words[:1] == ["added"] else ""


def listed(cwd: Path, story: str) -> list[str]:
    """The ids of the Tasks that fgraph show lists under the Story, run in cwd."""
    shown = fgraph(["show", story], cwd).out.splitlines()
    return [line.split()[0] for line in shown if line.startswith("  T-")]


def two_ids_or_one_refused(raced: Raced) -> bool:
    """Whether the two adds printed two ids, or one of them exited with two."""
    different = printed(raced.outer) != printed(raced.inner)
    return different or 2 in (raced.outer.status, raced.inner.status)


def listed_or_refused(outcome: Outcome, ids: list[str]) -> bool:
    """Whether the Task the add printed is among the ids listed, or the add was refused."""
    return printed(outcome) in ids or outcome.status == 2


class TestTwoAddsAtOneTime:
    @XFAIL
    def test_the_two_adds_print_two_ids_or_one_is_refused(self, raced: Raced) -> None:
        assert two_ids_or_one_refused(raced)

    @XFAIL
    def test_the_ids_listed_under_the_two_stories_are_all_different(self, raced: Raced) -> None:
        ids = listed(raced.worktrees.first, "S-0001") + listed(raced.worktrees.second, "S-0002")
        assert len(set(ids)) == len(ids)

    def test_a_refusal_is_one_line_of_a_record_being_written(self, raced: Raced) -> None:
        refused = [each for each in (raced.outer, raced.inner) if each.status == 2]
        assert all("is being written by another fgraph" in each.err for each in refused)

    def test_the_story_of_the_outer_lists_its_task_unless_it_was_refused(
        self, raced: Raced
    ) -> None:
        assert listed_or_refused(raced.outer, listed(raced.worktrees.first, "S-0001"))

    def test_the_story_of_the_inner_lists_its_task_unless_it_was_refused(
        self, raced: Raced
    ) -> None:
        assert listed_or_refused(raced.inner, listed(raced.worktrees.second, "S-0002"))


def test_two_adds_one_after_the_other_print_two_ids(worktrees: Worktrees) -> None:
    outputs = [
        fgraph(add_task("the first", "S-0001"), worktrees.first).out,
        fgraph(add_task("the second", "S-0002"), worktrees.second).out,
    ]
    assert outputs == ["added T-0003 to S-0001\n", "added T-0004 to S-0002\n"]
