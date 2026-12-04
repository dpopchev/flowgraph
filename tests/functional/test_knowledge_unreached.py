"""The criterion of S-0212: fgraph knowledge --unreached lists the live standing lines no query reaches.

Run end to end on a record in a temporary directory, through run() of the package, no git. The
tests assert on the refs listed, never on the day of a line.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run
from tests.functional.completed_story import ADD_FEATURE, ADD_STORY, STANDING_ALONE

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0212: fgraph knowledge takes no --unreached")

NONE_LINE = "no unreached live standing lines in the record\n"

ADD_TERM = ["add", "term", "gate", "--means", "a check"]
BARE = ["--decision", "a bare rule", "--standing"]
# S-0001 is completed: its notes are #1 bare standing (wanted), #2 governs a file, #3 about a
# term, #4 a finding with no mark, #5 a standing line, #6 the bare standing line that supersedes it.
ON_COMPLETED = (
    ["note", "S-0001", *BARE],
    ["note", "S-0001", "--decision", "a rule on a file", "--standing", "--governs", "src/gate.py"],
    ["note", "S-0001", "--decision", "a rule on a term", "--standing", "--about", "gate"],
    ["note", "S-0001", "--finding", "a finding with no mark"],
    ["note", "S-0001", "--decision", "a rule to supersede", "--standing"],
    ["note", "S-0001", "--decision", "its successor", "--standing", "--supersedes", "S-0001#5"],
)
ON_PENDING = (
    ADD_STORY,
    ADD_FEATURE,
    ["note", "S-0002", *BARE],
    ["note", "F-0001", *BARE],
)
RECORD = (*STANDING_ALONE, ADD_TERM, *ON_PENDING, *ON_COMPLETED)
PENDING_ONLY = (*STANDING_ALONE, *ON_PENDING)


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
            now=lambda: datetime(2026, 1, 1, tzinfo=UTC),
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def record(cwd: Path, script: Sequence[Sequence[str]]) -> None:
    """Run each command of the script in cwd."""
    for argv in script:
        fgraph(argv, cwd)


def refs(listed: Outcome) -> list[str]:
    """The refs of the lines of the text output, sorted: the third field of a line."""
    return sorted(line.split("  ")[2] for line in listed.out.splitlines())


def listed(tmp_path: Path, script: Sequence[Sequence[str]], *options: str) -> Outcome:
    """Build the record of the script in tmp_path and run knowledge --unreached on it."""
    record(tmp_path, script)
    return fgraph(["knowledge", "--unreached", *options], tmp_path)


class TestUnreachedOfARecordOfEveryCase:
    @XFAIL
    def test_unreached_exits_with_zero(self, tmp_path: Path) -> None:
        assert listed(tmp_path, RECORD).status == 0

    @XFAIL
    def test_unreached_lists_the_bare_line_and_its_successor_alone(self, tmp_path: Path) -> None:
        assert refs(listed(tmp_path, RECORD)) == ["S-0001#1", "S-0001#6"]

    @XFAIL
    def test_unreached_leaves_out_a_line_of_a_work_item_in_backlog(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "S-0002#1" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_line_of_a_started_work_item(self, tmp_path: Path) -> None:
        out = listed(tmp_path, [*RECORD, ["start", "S-0002"]])
        assert (out.status, "S-0002#1" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_line_of_a_feature_in_backlog(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "F-0001#1" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_line_that_governs_a_file(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "S-0001#2" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_line_about_a_term(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "S-0001#3" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_live_finding_with_no_mark(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "S-0001#4" in refs(out)) == (0, False)

    @XFAIL
    def test_unreached_leaves_out_a_line_a_later_line_supersedes(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD)
        assert (out.status, "S-0001#5" in refs(out)) == (0, False)


class TestUnreachedInJson:
    @XFAIL
    def test_json_lists_the_same_refs_under_lines(self, tmp_path: Path) -> None:
        record(tmp_path, RECORD)
        out = fgraph(["knowledge", "--unreached", "--format", "json"], tmp_path)
        assert sorted(line["ref"] for line in json.loads(out.out)["lines"]) == [
            "S-0001#1",
            "S-0001#6",
        ]


class TestUnreachedNarrowedToFindings:
    @XFAIL
    def test_unreached_of_the_finding_kind_says_none(self, tmp_path: Path) -> None:
        out = listed(tmp_path, RECORD, "--kind", "finding")
        assert (out.status, out.out) == (0, NONE_LINE)


class TestUnreachedOfARecordWithNoUnreachedLine:
    @XFAIL
    def test_unreached_of_pending_lines_alone_says_none(self, tmp_path: Path) -> None:
        out = listed(tmp_path, PENDING_ONLY)
        assert (out.status, out.out) == (0, NONE_LINE)

    @XFAIL
    def test_unreached_of_lines_on_a_file_and_a_term_says_none(self, tmp_path: Path) -> None:
        out = listed(tmp_path, [*STANDING_ALONE, ADD_TERM, *ON_COMPLETED[1:3]])
        assert (out.status, out.out) == (0, NONE_LINE)
