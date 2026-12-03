"""The criterion of B-0039: a write whose file reads back different is refused in one line.

A save of a work item, a Feature, a term or the queue that raises its mismatch error, as
write_checked raises it, makes the command exit with 2 and one line, never a traceback. The save
is replaced in the store run() takes, since no record makes a write read back different.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run
from flowgraph.feature.file import FeatureMismatchError, feature_file
from flowgraph.parent import make_feature_id
from flowgraph.record.queue_file import QUEUE, QueueMismatchError
from flowgraph.record.store import OpenStore, Store
from flowgraph.story import make_story_id
from flowgraph.term.model import TermMismatchError, term_file
from flowgraph.work_item.errors import WorkItemMismatchError
from flowgraph.work_item.file import work_item_path

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
XFAIL = pytest.mark.xfail(strict=True, reason="B-0039: a write read back different is no refusal")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: list[str], cwd: Path, open_store: OpenStore = open_files) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the store open_store gives."""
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
        open_git=lambda _: None,
        now=lambda: NOW,
    )
    return Outcome(status, "".join(out), "".join(err))


def refusing(error: Exception) -> Callable[..., None]:
    """A save that raises the error."""

    def save(*_: object) -> None:
        raise error

    return save


def replaced_work_item(error: Exception) -> OpenStore:
    def open_store(record: Path) -> Store:
        return replace(open_files(record), save_work_item=refusing(error))

    return open_store


def replaced_feature(error: Exception) -> OpenStore:
    def open_store(record: Path) -> Store:
        store = open_files(record)
        return replace(store, features=replace(store.features, save_feature=refusing(error)))

    return open_store


def replaced_term(error: Exception) -> OpenStore:
    def open_store(record: Path) -> Store:
        store = open_files(record)
        return replace(store, terms=replace(store.terms, save_term=refusing(error)))

    return open_store


def replaced_queue(error: Exception) -> OpenStore:
    def open_store(record: Path) -> Store:
        return replace(open_files(record), save_queue=refusing(error))

    return open_store


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A directory whose record holds a Feature, two Stories and a term."""
    for argv in (
        ["add", "feature", "a feature", "--criterion", "a developer sees it"],
        ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"],
        ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"],
        ["add", "term", "gate", "--means", "a check"],
    ):
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def cases(record: Path) -> list[tuple[list[str], OpenStore, str]]:
    """The argv, the store with one save replaced and the line each case is refused with."""
    dot = record / ".fgraph"
    work_item = work_item_path(dot, make_story_id(1))
    feature = feature_file(dot, make_feature_id(1))
    term = term_file(dot, "hall")
    queue = dot / QUEUE
    return [
        (
            ["note", "S-0001", "--finding", "a text"],
            replaced_work_item(
                WorkItemMismatchError(f"{work_item}: the Story written reads back different")
            ),
            f"{work_item}: the Story written reads back different",
        ),
        (
            ["note", "F-0001", "--finding", "a text"],
            replaced_feature(
                FeatureMismatchError(f"{feature}: the Feature written reads back different")
            ),
            f"{feature}: the Feature written reads back different",
        ),
        (
            ["add", "term", "hall", "--means", "a room"],
            replaced_term(TermMismatchError(f"{term}: the term written reads back different")),
            f"{term}: the term written reads back different",
        ),
        (
            ["reorder", "S-0002", "--before", "S-0001"],
            replaced_queue(QueueMismatchError(f"{queue}: the queue written reads back different")),
            f"{queue}: the queue written reads back different",
        ),
    ]


IDS = ["work-item", "feature", "term", "queue"]


@pytest.mark.parametrize("index", range(4), ids=IDS)
def test_the_command_run_on_the_files_alone_exits_with_zero(index: int, record: Path) -> None:
    argv = cases(record)[index][0]
    assert fgraph(argv, record).status == 0


@XFAIL
@pytest.mark.parametrize("index", range(4), ids=IDS)
def test_a_write_read_back_different_exits_with_two_and_one_line(index: int, record: Path) -> None:
    argv, open_store, line = cases(record)[index]
    outcome = fgraph(argv, record, open_store)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [f"fgraph: error: {line}"])
