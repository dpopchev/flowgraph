"""The criterion of B-0035: two fgraph add run at one time on one record get an id each.

Run end to end through `run` on a record in a temporary directory, the development off and no git,
each run given the lock of lock_files with a wait that does not wait. The second command runs
inside the first, after the first has read the ids taken and before it writes: two writes at one
time, the same on every run. Then four fgraph add run as threads, each a run() that opens the lock
of the record for itself, on the fake git of tests/functional/fake_git.py: flock holds per open file
description, so threads contend as processes do.
"""

import json
import threading
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest

from flowgraph.cli import open_files
from flowgraph.record.lock import lock_files
from flowgraph.store.store import OpenStore, Store
from tests.functional.command import Outcome, fgraph, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
FOUR = range(1, 5)


def locked(argv: Sequence[str], cwd: Path, open_store: OpenStore = open_files) -> Outcome:
    """Run the command at START in cwd, whose record is `.fgraph/`, on the store given, locked."""
    return fgraph(
        argv,
        cwd,
        START,
        open_store=open_store,
        lock_record=partial(lock_files, wait=lambda _: None),
    )


def racing(cwd: Path, inner: Sequence[str], kept: list[Outcome]) -> OpenStore:
    """The store of the record whose first save runs the inner command whole, kept, then saves."""

    def before[Saved](save: Callable[[Saved], None]) -> Callable[[Saved], None]:
        def saved(value: Saved) -> None:
            if not kept:
                kept.append(locked(inner, cwd))
            save(value)

        return saved

    def open_store(record: Path) -> Store:
        store = open_files(record)
        features = replace(store.features, save_feature=before(store.features.save_feature))
        return replace(store, save_work_item=before(store.save_work_item), features=features)

    return open_store


def story(title: str) -> list[str]:
    """The command that adds a Story of that title."""
    return ["add", "story", title, *CRITERION]


def feature(title: str) -> list[str]:
    """The command that adds a Feature of that title, with a criterion."""
    return ["add", "feature", title, "--criterion", "a developer sees it"]


def task(title: str) -> list[str]:
    """The command that adds a Task of that title to S-0001."""
    return ["add", "task", title, "--parent", "S-0001", "--output", "an output"]


PAIRS = {
    "story": (story("the first"), story("the second")),
    "feature": (feature("the first"), feature("the second")),
    "task": (task("the first"), task("the second")),
}


def listed(cwd: Path, kind: str) -> int:
    """How many items of that kind the record lists: in the buckets of status, or under S-0001."""
    if kind == "task":
        shown = locked(["show", "S-0001"], cwd).out.splitlines()
        return sum(1 for line in shown if line.startswith("  T-"))
    document = json.loads(locked(["status", "--format", "json"], cwd).out)
    return sum(len(bucket["items"]) for bucket in document["buckets"])


@dataclass(frozen=True)
class Raced:
    """The two adds run at one time: the outer, the inner and how many items are listed after."""

    outer: Outcome
    inner: Outcome
    listed: int


@pytest.fixture(params=sorted(PAIRS))
def raced(request: pytest.FixtureRequest, tmp_path: Path) -> Raced:
    kind: str = request.param
    if kind == "task":
        locked(story("the story"), tmp_path)
    first, second = PAIRS[kind]
    kept: list[Outcome] = []
    outer = locked(first, tmp_path, racing(tmp_path, second, kept))
    return Raced(outer, kept[0], listed(tmp_path, kind))


def added(outcome: Outcome) -> int:
    """How many lines of the output of the run start with added."""
    return sum(1 for line in outcome.out.splitlines() if line.startswith("added"))


class TestTwoAddsAtOneTime:
    def test_the_two_outputs_are_not_the_same_line(self, raced: Raced) -> None:
        assert raced.outer.out != raced.inner.out

    def test_every_add_that_printed_added_is_listed_after(self, raced: Raced) -> None:
        assert added(raced.outer) + added(raced.inner) == raced.listed


class TestTwoStoriesAtOneTime:
    @pytest.fixture
    def inner(self, tmp_path: Path) -> Outcome:
        first, second = PAIRS["story"]
        kept: list[Outcome] = []
        locked(first, tmp_path, racing(tmp_path, second, kept))
        return kept[0]

    def test_the_second_exits_with_two(self, inner: Outcome) -> None:
        assert inner.status == 2

    def test_the_second_says_the_record_is_being_written(
        self, inner: Outcome, tmp_path: Path
    ) -> None:
        assert inner.err.splitlines()[-1] == (
            f"fgraph: error: {tmp_path / '.fgraph'} is being written by another fgraph: "
            "run the command again"
        )

    def test_the_record_holds_the_first_alone(self, inner: Outcome, tmp_path: Path) -> None:
        assert sorted(each.name for each in (tmp_path / ".fgraph" / "items").iterdir()) == [
            "S-0001.toml"
        ]

    def test_the_story_kept_has_the_title_of_the_first(
        self, inner: Outcome, tmp_path: Path
    ) -> None:
        assert locked(["show", "S-0001"], tmp_path).out.splitlines()[0] == "S-0001  the first"

    def test_an_add_run_after_the_pair_is_given_s_0002(
        self, inner: Outcome, tmp_path: Path
    ) -> None:
        assert locked(story("the third"), tmp_path).out == "added S-0002\n"


def test_two_adds_one_after_the_other_print_two_ids(tmp_path: Path) -> None:
    outputs = [locked(story(title), tmp_path).out for title in ("the first", "the second")]
    assert outputs == ["added S-0001\n", "added S-0002\n"]


class TestStatusWhileAnAddIsMade:
    @pytest.fixture
    def kept(self, tmp_path: Path) -> tuple[Outcome, Outcome]:
        kept: list[Outcome] = []
        outer = locked(story("the first"), tmp_path, racing(tmp_path, ["status"], kept))
        return outer, kept[0]

    def test_status_exits_with_zero(self, kept: tuple[Outcome, Outcome]) -> None:
        assert kept[1].status == 0

    def test_the_add_prints_added_s_0001(self, kept: tuple[Outcome, Outcome]) -> None:
        assert kept[0].out == "added S-0001\n"


@dataclass(frozen=True)
class Threads:
    """Four fgraph add run at one time as threads: the repository and the runs."""

    repo: FakeGit
    outcomes: list[Outcome]


def add_at_the_gate(repo: FakeGit, gate: threading.Barrier, number: int) -> Outcome:
    """Run the add of the story of that number, once every thread is at the gate."""
    gate.wait()
    return fgraph_on_fake(
        story(f"title {number}"),
        repo.checkout,
        repo,
        lock_record=partial(lock_files, wait=time.sleep),
    )


@pytest.fixture(scope="module")
def threads(tmp_path_factory: pytest.TempPathFactory) -> Threads:
    """Four fgraph add story started together on a fake repository with one commit, joined."""
    repo = FakeGit(tmp_path_factory.mktemp("project"))
    repo.commit_all(repo.checkout, "chore: begin")
    (repo.checkout / ".fgraph").mkdir()
    gate = threading.Barrier(len(FOUR))
    with ThreadPoolExecutor(max_workers=len(FOUR)) as pool:
        started = [pool.submit(add_at_the_gate, repo, gate, number) for number in FOUR]
        return Threads(repo, [each.result() for each in started])


class TestFourAddsAsThreads:
    def test_the_four_are_given_four_ids(self, threads: Threads) -> None:
        assert sorted(each.out for each in threads.outcomes) == [
            f"added S-000{number}\n" for number in FOUR
        ]

    def test_every_one_exits_with_zero(self, threads: Threads) -> None:
        assert [each.status for each in threads.outcomes] == [0, 0, 0, 0]

    def test_the_record_holds_four_files(self, threads: Threads) -> None:
        assert len(list((threads.repo.checkout / ".fgraph" / "items").iterdir())) == 4

    def test_the_log_holds_the_four_commits(self, threads: Threads) -> None:
        logged = [message for _, message in threads.repo.subjects("main")][::-1]
        assert sorted(logged[:4]) == [f"fgraph: add S-000{number} in the record" for number in FOUR]

    def test_nothing_is_left_uncommitted(self, threads: Threads) -> None:
        assert threads.repo.uncommitted(threads.repo.checkout) == []
