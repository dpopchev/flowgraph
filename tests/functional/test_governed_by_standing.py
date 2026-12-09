"""The criterion of B-0115: the reads of a file list the live lines that are not open.

Run end to end through `run` on a record in a temporary directory: an open line, a standing one
and a standing one a later line supersedes all govern src/a.py.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
GOVERNS = ("--governs", "src/a.py")
RECORD = (
    ["add", "story", "s one", *CRITERION],
    ["add", "task", "edit a", "--parent", "S-0001", "--output", "changed: src/a.py"],
    ["note", "S-0001", "--finding", "OPENLINE rule?", "--mark", "open", *GOVERNS],
    ["note", "S-0001", "--decision", "STANDINGLINE rule", "--mark", "standing", *GOVERNS],
    ["note", "S-0001", "--decision", "OLDLINE rule", "--mark", "standing", *GOVERNS],
    [
        *("note", "S-0001", "--decision", "NEWLINE rule", "--mark", "standing", *GOVERNS),
        *("--supersedes", "S-0001#3"),
    ],
)
LIVE = (
    "  decision  2026-01-01 UTC  S-0001#4  NEWLINE rule  (standing)\n"
    "  decision  2026-01-01 UTC  S-0001#2  STANDINGLINE rule  (standing)\n"
)


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record whose lines govern src/a.py: open, standing, and a standing one superseded."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("a\n", encoding="utf-8")
    for argv in RECORD:
        assert fgraph(argv, tmp_path).status == 0
    return tmp_path


def governed_by(out: str) -> str:
    """The text of an answer from its Governed by heading to the next heading."""
    return out.partition("Governed by\n")[2].partition("Terms\n")[0]


def test_about_file_through_lists_the_live_standing_lines_alone(record: Path) -> None:
    assert governed_by(fgraph(["about", "src/a.py", "--through"], record).out) == LIVE


def test_about_file_lists_the_live_standing_lines_alone(record: Path) -> None:
    assert governed_by(fgraph(["about", "src/a.py"], record).out) == LIVE


def test_brief_lists_the_live_standing_lines_alone(record: Path) -> None:
    assert fgraph(["brief", "S-0001"], record).out.partition("Governed by\n")[2] == LIVE
