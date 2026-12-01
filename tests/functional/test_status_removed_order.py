"""The criterion of the order of Removed: `fgraph status` lists the last removed first.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command one second after the one before it, which is what orders the removals.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(strict=True, reason="S-0122: Removed is listed by kind and number")
ID_LINE = re.compile(r"^  ([A-Z]+-[0-9]{4})  ")


def story(number: int, *under: str) -> list[str]:
    """The command that adds the Story of that title, under the Feature when one is given."""
    return ["add", "story", f"title {number}", *CRITERION, *under]


def remove(item: str) -> list[str]:
    """The command that removes the item."""
    return ["remove", item, "--reason", f"why {item}"]


THREE = [story(1), story(2), story(3)]
OUT_OF_ORDER = [*THREE, remove("S-0001"), remove("S-0003"), remove("S-0002")]
BETWEEN = [
    ["add", "feature", "a feature title", "--criterion", "a criterion"],
    story(1),
    story(2),
    story(3, "--parent", "F-0001"),
    remove("S-0001"),
    remove("F-0001"),
    remove("S-0002"),
]
AS_WRITTEN = [story(1), story(2), remove("S-0002"), remove("S-0001")]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, at: datetime) -> Outcome:
    """Run the command at that time in cwd, whose record is `.fgraph/`, on the files of it."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: at,
    )
    return Outcome(status, "".join(out), "".join(err))


def after(cwd: Path, argvs: Sequence[Sequence[str]], last: Sequence[str]) -> Outcome:
    """Run each command in cwd a second after the one before, then the last; its outcome."""
    for seconds, argv in enumerate(argvs):
        fgraph(argv, cwd, START + timedelta(seconds=seconds))
    return fgraph(last, cwd, START + timedelta(seconds=len(argvs)))


def ids(out: str) -> list[str]:
    """The id of each line of an item, in the order listed."""
    matches = (ID_LINE.match(line) for line in out.splitlines())
    return [match.group(1) for match in matches if match]


def removed_ids(out: str) -> list[str]:
    """The ids of the items of the bucket Removed of the JSON, the last bucket of the document."""
    return [each["id"] for each in json.loads(out)["buckets"][-1]["items"]]


class TestRemovedOutOfTheOrderOfTheirNumbers:
    @XFAIL
    def test_status_lists_the_last_removed_first(self, tmp_path: Path) -> None:
        listed = after(tmp_path, OUT_OF_ORDER, ["status", "--all"])
        assert ids(listed.out) == ["S-0002", "S-0003", "S-0001"]

    @XFAIL
    def test_status_as_json_lists_them_in_that_order(self, tmp_path: Path) -> None:
        listed = after(tmp_path, OUT_OF_ORDER, ["status", "--all", "--format", "json"])
        assert removed_ids(listed.out) == ["S-0002", "S-0003", "S-0001"]

    @XFAIL
    def test_watch_lists_them_in_that_order(self, tmp_path: Path) -> None:
        watched = after(tmp_path, OUT_OF_ORDER, ["watch", "--all", "--count", "1"])
        assert ids(watched.out) == ["S-0002", "S-0003", "S-0001"]


class TestAFeatureRemovedBetweenTwoStories:
    @XFAIL
    def test_status_places_it_by_the_time_it_was_removed(self, tmp_path: Path) -> None:
        listed = after(tmp_path, BETWEEN, ["status", "--all"])
        assert ids(listed.out) == ["S-0002", "F-0001", "S-0001"]


class TestRemovedInTheOrderOfTheirNumbers:
    def test_status_lists_the_record_as_written(self, tmp_path: Path) -> None:
        listed = after(tmp_path, AS_WRITTEN, ["status"])
        assert ids(listed.out) == ["S-0001", "S-0002"]


class TestRemovedAtOneTime:
    def test_status_lists_them_by_number(self, tmp_path: Path) -> None:
        for argv in [*THREE, remove("S-0003"), remove("S-0001"), remove("S-0002")]:
            fgraph(argv, tmp_path, START)
        listed = fgraph(["status"], tmp_path, START)
        assert ids(listed.out) == ["S-0001", "S-0002", "S-0003"]
