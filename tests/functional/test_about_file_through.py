"""The criterion of S-0178: fgraph about FILE --through lists the rules that hold for a file.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so a --governs path is kept as given and a path is answered by
the lines that govern it.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0178: fgraph about of a file lists no term its lines reach"
)
RECORD = (
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a path of work at one time"],
    ["relate", "gate", "part-of", "lane"],
    ["add", "story", "the first title", *CRITERION],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds a state",
        "--governs",
        "src/gate.py",
        "--governs",
        "src/old.py",
    ],
    [
        "note",
        "S-0001",
        "--decision",
        "the gate holds no state",
        "--governs",
        "src/gate.py",
        "--about",
        "gate",
        "--supersedes",
        "S-0001#1",
    ],
)
TEXT = (
    "Governed by\n"
    "  decision  2026-01-01  S-0001  the gate holds no state\n"
    "Terms\n"
    "  gate  a check before a landing  (S-0001#2 about gate)\n"
    "  lane  a path of work at one time  (gate part of lane)\n"
)
TERMS = [
    {
        "from": "S-0001#2",
        "meaning": "a check before a landing",
        "name": "gate",
        "relation": "about",
    },
    {
        "from": "gate",
        "meaning": "a path of work at one time",
        "name": "lane",
        "relation": "part of",
    },
]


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
    """A live line about gate, part of lane, governing src/gate.py; a superseded one on two."""
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def last_error_line(outcome: Outcome) -> str:
    """The last line the run wrote to its error output."""
    return outcome.err.strip().splitlines()[-1]


def as_json(record: Path) -> dict[str, Any]:
    """The document `fgraph about src/gate.py --through --format json` prints."""
    return json.loads(fgraph(["about", "src/gate.py", "--through", "--format", "json"], record).out)


@XFAIL
def test_the_text_lists_the_live_line_and_the_terms_it_reaches(record: Path) -> None:
    assert fgraph(["about", "src/gate.py", "--through"], record).out == TEXT


@XFAIL
def test_the_json_lists_the_terms_with_their_edges(record: Path) -> None:
    assert as_json(record)["terms"] == TERMS


@XFAIL
def test_the_json_lists_the_live_line_alone(record: Path) -> None:
    governed_by = as_json(record)["governed_by"]
    assert [part["ref"] for part in governed_by] == ["S-0001#2"]


@XFAIL
def test_the_json_holds_four_keys(record: Path) -> None:
    assert sorted(as_json(record)) == ["governed_by", "kind", "path", "terms"]


@XFAIL
def test_a_file_only_a_superseded_line_governs_is_said_so_in_one_line(record: Path) -> None:
    outcome = fgraph(["about", "src/old.py", "--through"], record)
    assert (outcome.status, outcome.out) == (0, "no live line of the record governs src/old.py\n")


@XFAIL
def test_a_term_is_refused_in_one_line(record: Path) -> None:
    outcome = fgraph(["about", "gate", "--through"], record)
    assert (outcome.status, last_error_line(outcome)) == (
        2,
        "fgraph: error: --through is answered for a work item, the ref of a knowledge line "
        "or a file: gate is none of them",
    )


def test_about_without_through_lists_both_lines(record: Path) -> None:
    assert fgraph(["about", "src/gate.py"], record).out == (
        "Governed by\n"
        "  decision  2026-01-01  S-0001  the gate holds no state\n"
        "  decision  2026-01-01  S-0001  the gate holds a state\n"
    )
