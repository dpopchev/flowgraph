"""The criterion of the times of the flow of status: lead time, cycle time and held share.

Run end to end on a record in a temporary directory, through the file adapters of the package,
each command at a time of its own. `S-0001` is created at the first day, started a day later and
completed three days after that; `S-0002` is created at the first day, started two days later and
is in progress at the time of the reads, four days after the first. The document of
`status --format json` and the text of `status --times` list the lead time, the cycle time and the
held share of each; the text of `status` without `--times` lists no line of them.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

DAY = datetime(2026, 1, 1, tzinfo=UTC)
AT = DAY + timedelta(days=4)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(strict=True, reason="S-0192: fgraph status lists no time of the flow")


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
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            open_git=lambda _: None,
            now=lambda: at,
            load_config=read_config,
        )
    except SystemExit as refused:
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def kept(cwd: Path) -> dict[str, bytes]:
    """The bytes of every file under `.fgraph/` of cwd, by its path."""
    root = cwd / ".fgraph"
    return {str(each): each.read_bytes() for each in sorted(root.rglob("*")) if each.is_file()}


@dataclass(frozen=True)
class Reads:
    """What the record held before the reads, what they printed and what it held after."""

    before: dict[str, bytes]
    text: Outcome
    again_text: Outcome
    plain: Outcome
    document: Outcome
    again_document: Outcome
    after: dict[str, bytes]


def built(cwd: Path) -> Reads:
    """Build the record, then read it at AT: status --times and --format json twice, plain once."""
    day = timedelta(days=1)
    steps: list[tuple[datetime, list[str]]] = [
        (DAY, ["add", "story", "a first title", *CRITERION]),
        (DAY, ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]),
        (DAY, ["add", "story", "a second title", *CRITERION]),
        (DAY, ["add", "task", "a task title", "--parent", "S-0002", "--output", "an output"]),
        (DAY, ["add", "story", "a third title", *CRITERION]),
        (DAY + day, ["start", "S-0001"]),
        (DAY + day, ["start", "T-0001"]),
        (DAY + 2 * day, ["start", "S-0002"]),
        (DAY + 4 * day, ["complete", "T-0001"]),
        (DAY + 4 * day, ["complete", "S-0001"]),
    ]
    for at, argv in steps:
        fgraph(argv, cwd, at)
    before = kept(cwd)
    text = fgraph(["status", "--times"], cwd, AT)
    again_text = fgraph(["status", "--times"], cwd, AT)
    plain = fgraph(["status"], cwd, AT)
    document = fgraph(["status", "--format", "json"], cwd, AT)
    again_document = fgraph(["status", "--format", "json"], cwd, AT)
    return Reads(before, text, again_text, plain, document, again_document, kept(cwd))


@pytest.fixture(scope="module")
def reads(tmp_path_factory: pytest.TempPathFactory) -> Reads:
    return built(tmp_path_factory.mktemp("flow"))


def below(out: str, item: str) -> str:
    """The line right after the first line whose stripped text starts with the id."""
    lines = out.splitlines()
    first = next(i for i, line in enumerate(lines) if line.strip().startswith(item))
    return lines[first + 1] if first + 1 < len(lines) else ""


def flow_of(out: str, item: str) -> Any:
    """The flow of the item of that id among the items of the buckets of the document."""
    buckets = json.loads(out)["buckets"]
    return next(each for b in buckets for each in b["items"] if each["id"] == item)["flow"]


@XFAIL
def test_the_text_lists_the_times_of_the_completed_story(reads: Reads) -> None:
    assert below(reads.text.out, "S-0001") == "  lead 4d, cycle 3d, held 25%"


@XFAIL
def test_the_text_lists_the_times_of_the_story_in_progress(reads: Reads) -> None:
    assert below(reads.text.out, "S-0002") == "  lead 4d, cycle 2d, held 50%"


@XFAIL
def test_the_document_holds_the_times_of_the_completed_story(reads: Reads) -> None:
    assert flow_of(reads.document.out, "S-0001") == {
        "cycle_seconds": 259200,
        "held_share": 0.25,
        "lead_seconds": 345600,
    }


@XFAIL
def test_the_document_holds_the_times_of_the_story_in_progress(reads: Reads) -> None:
    assert flow_of(reads.document.out, "S-0002") == {
        "cycle_seconds": 172800,
        "held_share": 0.5,
        "lead_seconds": 345600,
    }


def test_status_without_times_lists_no_line_of_the_times(reads: Reads) -> None:
    assert not below(reads.plain.out, "S-0001").startswith("  lead ")


def test_two_runs_at_one_time_print_the_same_bytes(reads: Reads) -> None:
    first = (reads.text.out, reads.document.out)
    assert first == (reads.again_text.out, reads.again_document.out)


def test_the_runs_write_nothing(reads: Reads) -> None:
    assert reads.after == reads.before
