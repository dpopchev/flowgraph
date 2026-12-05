"""The criterion of S-0197: a day that `fgraph` prints in text is a day in UTC and says UTC.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0197: a day fgraph prints says no zone")
NOW = datetime(2026, 1, 1, tzinfo=UTC)
LATE_AT_MINUS_TWO = datetime(2026, 1, 1, 23, 30, tzinfo=timezone(timedelta(hours=-2)))
ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
NOTE = ["note", "S-0001", "--finding", "the file holds it"]
ADD_TERM = ["add", "term", "gate", "--means", "a check before a landing"]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path, now: datetime = NOW) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, at the time now."""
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
        now=lambda: now,
    )
    return Outcome(status, "".join(out), "".join(err))


@XFAIL
def test_show_lists_the_day_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path)
    assert fgraph(["show", "S-0001"], tmp_path).out.endswith(
        "Tasks (0)\nKnowledge (1)\n  finding  2026-01-01 UTC  the file holds it\n"
    )


@XFAIL
def test_show_lists_the_utc_day_of_a_note_made_at_another_offset(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path, LATE_AT_MINUS_TWO)
    assert fgraph(["show", "S-0001"], tmp_path).out.endswith(
        "  finding  2026-01-02 UTC  the file holds it\n"
    )


@XFAIL
def test_knowledge_lists_the_day_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_STORY, tmp_path)
    fgraph(NOTE, tmp_path)
    assert fgraph(["knowledge"], tmp_path).out.startswith(
        "2026-01-01 UTC  finding  S-0001#1  the file holds it"
    )


@XFAIL
def test_a_term_shows_the_day_added_in_utc(tmp_path: Path) -> None:
    fgraph(ADD_TERM, tmp_path)
    assert fgraph(["show", "gate"], tmp_path).out.endswith("  added  2026-01-01 UTC\n")
