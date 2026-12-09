"""The criterion of S-0228: fgraph context prints the term names and the live standing lines too.

Run end to end on a record in a temporary directory, through run() of the package.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def on_day(argv: list[str], cwd: Path, day: int = 1) -> Outcome:
    """Run the command in cwd on the files of its record, on that day of January 2026."""
    return fgraph(argv, cwd, datetime(2026, 1, day, tzinfo=UTC))


def record(cwd: Path) -> None:
    """Fill cwd with a story, a project term, a process term, two standing lines and an open one."""
    script: list[tuple[int, list[str]]] = [
        (1, ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]),
        (1, ["add", "term", "agent", "--means", "a host of a session"]),
        (1, ["add", "term", "backlog", "--means", "the work not yet started"]),
        (
            2,
            [
                "note",
                "S-0001",
                "--decision",
                "first standing",
                "--mark",
                "standing",
                "--governs",
                "src/a.py",
                "--about",
                "agent",
            ],
        ),
        (
            3,
            [
                "note",
                "S-0001",
                "--decision",
                "second standing",
                "--mark",
                "standing",
                "--about",
                "agent",
            ],
        ),
        (4, ["note", "S-0001", "--finding", "an open question", "--mark", "open"]),
    ]
    for day, argv in script:
        on_day(argv, cwd, day)


def closing_terms(count: int) -> str:
    """The closing line that counts the term names left out."""
    return f"... {count} more terms: fgraph terms\n"


def closing_standing(count: int) -> str:
    """The closing line that counts the standing lines left out."""
    return f"... {count} more standing lines: fgraph knowledge --live --mark standing\n"


def closing_open(count: int) -> str:
    """The closing line that counts the open lines left out."""
    return f"... {count} more: fgraph knowledge --live\n"


@pytest.fixture(scope="module")
def cwd(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("vocabulary")
    record(path)
    return path


@pytest.fixture(scope="module")
def status(cwd: Path) -> Outcome:
    return on_day(["status"], cwd)


@pytest.fixture(scope="module")
def printed(cwd: Path) -> Outcome:
    return on_day(["context"], cwd)


@pytest.fixture(scope="module")
def lines(printed: Outcome) -> list[str]:
    return printed.out.splitlines()


class TestTheContextOfARecordWithTermsAndStandingLines:
    def test_context_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_the_project_terms_are_named_on_their_own_line(self, lines: list[str]) -> None:
        assert "project: agent" in lines

    def test_the_process_terms_are_named_on_their_own_line(self, lines: list[str]) -> None:
        assert "process: backlog" in lines

    def test_a_standing_line_holds_its_ref_its_files_its_terms_and_its_text(
        self, lines: list[str]
    ) -> None:
        assert "S-0001#1  src/a.py  agent  first standing" in lines

    def test_a_standing_line_without_a_file_says_no_file(self, lines: list[str]) -> None:
        assert "S-0001#2  no file  agent  second standing" in lines

    def test_the_standing_lines_are_newest_first(self, lines: list[str]) -> None:
        assert lines.index("S-0001#2  no file  agent  second standing") < lines.index(
            "S-0001#1  src/a.py  agent  first standing"
        )

    def test_the_open_lines_follow_the_standing_lines(self, lines: list[str]) -> None:
        assert lines.index("S-0001#1  src/a.py  agent  first standing") < next(
            index for index, line in enumerate(lines) if "an open question" in line
        )


@pytest.fixture(scope="module")
def budget(status: Outcome) -> int:
    return len(status.out) + len(closing_terms(2)) + len(closing_standing(2)) + len(closing_open(1))


@pytest.fixture(scope="module")
def narrow(cwd: Path, budget: int) -> Outcome:
    return on_day(["context", "--budget", str(budget)], cwd)


class TestTheContextUnderANarrowBudget:
    def test_the_names_and_the_standing_lines_left_out_are_counted(
        self, narrow: Outcome, status: Outcome
    ) -> None:
        assert narrow.out.removeprefix(status.out) == (
            closing_terms(2) + closing_standing(2) + closing_open(1)
        )

    def test_the_output_is_within_the_budget(self, narrow: Outcome, budget: int) -> None:
        assert len(narrow.out) <= budget


class TestTheHelpOfContextNamesWhatItPrints:
    def test_the_help_names_the_term_names(self, cwd: Path) -> None:
        assert "term names" in " ".join(fgraph(["context", "--help"], cwd).out.split())

    def test_the_help_names_the_standing_lines(self, cwd: Path) -> None:
        assert "standing lines" in " ".join(fgraph(["context", "--help"], cwd).out.split())
