"""The criterion of S-0177: fgraph about REF --through lists what a superseded line touched.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so a --governs path is kept as given and no branch is made.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0177: fgraph about tells nothing of what a superseded line touched"
)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD = (
    ["add", "story", "the first title", *CRITERION],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds a state",
        "--governs",
        "src/gate.py",
        "--governs",
        "src/lane.py",
    ],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds no state",
        "--governs",
        "src/gate.py",
        "--supersedes",
        "S-0001#1",
    ],
    ["add", "story", "the second title", *CRITERION],
    [
        "add",
        "task",
        "change the gate",
        "--parent",
        "S-0002",
        "--output",
        "changed: src/gate.py holds the gate",
    ],
    ["start", "S-0002"],
    ["add", "story", "the third title", *CRITERION],
    [
        "add",
        "task",
        "change the lane",
        "--parent",
        "S-0003",
        "--output",
        "changed: src/lane.py holds the lane",
    ],
)
TEXT = (
    "S-0001#1  the gate holds a state\n"
    "  superseded by (1)\n"
    "    S-0001#2  2026-01-01  the gate holds no state\n"
    "  governs (2)\n"
    "    src/gate.py\n"
    "    src/lane.py\n"
    "  started on them (1)\n"
    "    S-0002  in-progress  the second title  (names src/gate.py)\n"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on the files of that record."""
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
            now=lambda: NOW,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A superseded line on two files; S-0002 started on one, S-0003 in Backlog on the other."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def document(record: Path) -> dict[str, object]:
    """The JSON document of the superseded line."""
    out = fgraph(["about", "S-0001#1", "--through", "--format", "json"], record).out
    return json.loads(out)


@XFAIL
def test_the_text_lists_the_superseding_line_the_files_and_the_started_work_item(
    record: Path,
) -> None:
    assert fgraph(["about", "S-0001#1", "--through"], record).out == TEXT


@XFAIL
def test_a_ref_is_read_in_any_spelling_of_its_id(record: Path) -> None:
    assert fgraph(["about", "s1#1", "--through"], record).out == TEXT


@XFAIL
def test_the_json_holds_seven_keys(record: Path) -> None:
    assert sorted(document(record)) == [
        "governs",
        "item",
        "kind",
        "ref",
        "started",
        "superseded_by",
        "text",
    ]


@XFAIL
def test_the_json_lists_the_started_work_item_with_the_file_it_names(record: Path) -> None:
    assert document(record)["started"] == [
        {
            "bucket": "in-progress",
            "id": "S-0002",
            "names": ["src/gate.py"],
            "title": "the second title",
        }
    ]


@XFAIL
def test_the_json_lists_the_superseding_line(record: Path) -> None:
    superseded_by = document(record)["superseded_by"]
    assert [line["ref"] for line in superseded_by] == ["S-0001#2"]  # type: ignore[index]


@XFAIL
def test_the_json_lists_the_files_it_governs(record: Path) -> None:
    assert document(record)["governs"] == ["src/gate.py", "src/lane.py"]


@XFAIL
def test_a_live_line_lists_no_superseding_line(record: Path) -> None:
    out = fgraph(["about", "S-0001#2", "--through"], record).out
    assert out.startswith("S-0001#2  ") and "superseded by" not in out


@XFAIL
def test_a_ref_no_line_holds_is_refused_in_one_line(record: Path) -> None:
    outcome = fgraph(["about", "S-0001#9", "--through"], record)
    assert (outcome.status, outcome.err.strip().splitlines()[-1]) == (
        2,
        "fgraph: error: S-0001#9 is no knowledge line of the record: "
        "fgraph knowledge lists each line with its ref",
    )


def test_a_ref_without_through_is_still_refused(record: Path) -> None:
    assert fgraph(["about", "S-0001#1"], record).status == 2
