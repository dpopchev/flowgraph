"""The criterion of S-0357, its Backlog, Completed and Removed part: each lists 5 lines by default.

With nothing configured, 7 items in Backlog, 7 completed and 7 removed each list their first 5,
then `... 2 more`, the heading counting all 7; `fgraph status` and a frame of `fgraph watch` alike.
Completed and Removed hold at 5 already, so those tests pass on their first run; a removed item
takes two lines, its title and its reason.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

START = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
SEVEN = range(1, 8)


def story(number: int) -> list[str]:
    """The command that adds the Story of that number."""
    return ["add", "story", f"title {number}", *CRITERION]


def completed(number: int) -> list[list[str]]:
    """The commands that add the Story of that number with one Task and complete both."""
    story_id, task = f"S-{number:04}", f"T-{number:04}"
    return [
        story(number),
        ["add", "task", "a task title", "--parent", story_id, "--output", "an output"],
        ["start", story_id],
        ["start", task],
        ["complete", task, "--commit", f"abc123{number}"],
        ["complete", story_id, "--commit", f"abc123{number}"],
    ]


def removed(number: int) -> list[list[str]]:
    """The commands that add the Story of that number and remove it."""
    return [story(number), ["remove", f"S-{number:04}", "--reason", "a reason"]]


BACKLOG = [story(number) for number in SEVEN]
COMPLETED = [argv for number in SEVEN for argv in completed(number)]
REMOVED = [argv for number in SEVEN for argv in removed(number)]


def after(cwd: Path, argvs: Sequence[Sequence[str]], last: Sequence[str]) -> Outcome:
    """Run each command in cwd a second after the one before, then the last; its outcome."""
    for seconds, argv in enumerate(argvs):
        fgraph(argv, cwd, START + timedelta(seconds=seconds), wait=lambda _: None)
    return fgraph(last, cwd, START + timedelta(seconds=len(argvs)), wait=lambda _: None)


def block(out: str, heading: str) -> list[str]:
    """The lines of the block of that heading, up to the next heading."""
    lines = out.splitlines()
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].startswith(" ")), None)
    return lines[start : end or len(lines)]


def test_status_lists_5_of_7_in_the_backlog(tmp_path: Path) -> None:
    listed = block(after(tmp_path, BACKLOG, ["status"]).out, "Backlog (7)")
    items = [line for line in listed if line.startswith("  S-")]
    assert (len(items), "  ... 2 more" in listed) == (5, True)


def test_status_lists_5_of_7_completed(tmp_path: Path) -> None:
    listed = block(after(tmp_path, COMPLETED, ["status"]).out, "Completed (7)")
    assert (len(listed), listed[-1]) == (7, "  ... 2 more")


def test_status_lists_5_of_7_removed(tmp_path: Path) -> None:
    listed = block(after(tmp_path, REMOVED, ["status"]).out, "Removed (7)")
    assert (len(listed), listed[-1]) == (12, "  ... 2 more")


def test_watch_lists_5_of_7_in_the_backlog(tmp_path: Path) -> None:
    out = after(tmp_path, BACKLOG, ["watch", "--count", "1"]).out
    assert "  ... 2 more\n" in out and "  S-0005  []  title 5\n" in out
    assert "  S-0006" not in out


def test_watch_lists_5_of_7_completed(tmp_path: Path) -> None:
    listed = block(after(tmp_path, COMPLETED, ["watch", "--count", "1"]).out, "Completed (7)")
    assert (len(listed), listed[-1]) == (7, "  ... 2 more")


def test_watch_lists_5_of_7_removed(tmp_path: Path) -> None:
    listed = block(after(tmp_path, REMOVED, ["watch", "--count", "1"]).out, "Removed (7)")
    assert (len(listed), listed[-1]) == (12, "  ... 2 more")
