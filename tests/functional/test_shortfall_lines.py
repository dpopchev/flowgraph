"""The criterion of S-0245: fgraph shortfall lists the live standing lines that govern no file and
are about no term, by ref, whatever the bucket of their item.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from collections.abc import Sequence
from itertools import takewhile
from pathlib import Path

import pytest

from tests.functional.command import fgraph
from tests.functional.completed_story import ADD_FEATURE, ADD_STORY, STANDING_ALONE

pytestmark = pytest.mark.functional

HEADING = "standing-line-no-file-no-term"
ADD_TERM = ["add", "term", "gate", "--means", "a check"]
BARE = ["--decision", "a bare rule", "--mark", "standing"]
# S-0001 is completed: #1 bare standing, #2 governs a file, #3 about a term, #4 a finding with no
# mark, #5 a standing line that #6 supersedes, #6 bare standing (listed, as #1).
ON_COMPLETED = (
    ["note", "S-0001", *BARE],
    [
        "note",
        "S-0001",
        "--decision",
        "a rule on a file",
        "--mark",
        "standing",
        "--governs",
        "src/gate.py",
    ],
    ["note", "S-0001", "--decision", "a rule on a term", "--mark", "standing", "--about", "gate"],
    ["note", "S-0001", "--finding", "a finding with no mark"],
    ["note", "S-0001", "--decision", "a rule to supersede", "--mark", "standing"],
    [
        "note",
        "S-0001",
        "--decision",
        "its successor",
        "--mark",
        "standing",
        "--supersedes",
        "S-0001#5",
    ],
)
# Backlog items: a bare standing line and an open question, neither about a term nor a file.
ON_PENDING = (
    ADD_STORY,
    ADD_FEATURE,
    ["note", "S-0002", *BARE],
    ["note", "S-0002", "--finding", "an open question", "--mark", "open"],
    ["note", "F-0001", *BARE],
)
RECORD = (*STANDING_ALONE, ADD_TERM, *ON_PENDING, *ON_COMPLETED)


def record(cwd: Path, script: Sequence[Sequence[str]]) -> None:
    """Run each command of the script in cwd."""
    for argv in script:
        fgraph(argv, cwd)


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under root with its bytes."""
    return {str(path): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def bare_section(out: str) -> list[str]:
    """The indented lines under the heading of the kind, up to the next kind, sorted."""
    lines = out.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith(HEADING))
    return sorted(takewhile(lambda line: line.startswith("  "), lines[start + 1 :]))


class TestARecordWithBareStandingLinesInEveryBucket:
    def test_shortfall_lists_each_bare_standing_line_by_its_ref(self, tmp_path: Path) -> None:
        record(tmp_path, RECORD)
        out = fgraph(["shortfall"], tmp_path)
        assert (out.status, bare_section(out.out)) == (
            0,
            [
                "  F-0001#1  a bare rule",
                "  S-0001#1  a bare rule",
                "  S-0001#6  its successor",
                "  S-0002#1  a bare rule",
            ],
        )

    def test_the_heading_counts_the_lines_listed(self, tmp_path: Path) -> None:
        record(tmp_path, RECORD)
        assert f"{HEADING} (4)\n" in fgraph(["shortfall"], tmp_path).out

    def test_shortfall_leaves_out_an_open_line_and_a_line_of_another_mark(
        self, tmp_path: Path
    ) -> None:
        record(tmp_path, RECORD)
        assert "an open question" not in fgraph(["shortfall"], tmp_path).out

    def test_shortfall_leaves_out_a_line_that_governs_a_file_or_is_about_a_term(
        self, tmp_path: Path
    ) -> None:
        record(tmp_path, RECORD)
        out = fgraph(["shortfall"], tmp_path).out
        assert ("a rule on a file" in out, "a rule on a term" in out) == (False, False)

    def test_shortfall_leaves_out_a_superseded_line_and_an_unmarked_finding(
        self, tmp_path: Path
    ) -> None:
        record(tmp_path, RECORD)
        out = fgraph(["shortfall"], tmp_path).out
        assert ("a rule to supersede" in out, "a finding with no mark" in out) == (False, False)

    def test_shortfall_writes_nothing(self, tmp_path: Path) -> None:
        record(tmp_path, RECORD)
        before = tree_bytes(tmp_path)
        fgraph(["shortfall"], tmp_path)
        assert tree_bytes(tmp_path) == before


class TestARecordWithNoBareStandingLine:
    def test_shortfall_prints_the_heading_with_the_count_0(self, tmp_path: Path) -> None:
        record(tmp_path, [ADD_TERM, ADD_STORY])
        out = fgraph(["shortfall"], tmp_path)
        tail = (
            f"{HEADING} (0)\nstanding-line-path-gone (0)\ndoc-no-standing-line (0)\n"
            "term-no-module (0)\npackage-no-term (0)\n"
            "nothing was read under src/: term-no-module and package-no-term list nothing\n"
        )
        assert (out.status, out.out.endswith(tail)) == (0, True)


class TestBareStandingLinesInJson:
    def test_json_lists_each_bare_line_with_no_bucket(self, tmp_path: Path) -> None:
        record(tmp_path, RECORD)
        out = fgraph(["shortfall", "--format", "json"], tmp_path)
        found = json.loads(out.out)["kinds"][2]
        assert (found["kind"], sorted(each["subject"] for each in found["found"])) == (
            HEADING,
            ["F-0001#1", "S-0001#1", "S-0001#6", "S-0002#1"],
        )
        assert all(each["bucket"] is None for each in found["found"])
