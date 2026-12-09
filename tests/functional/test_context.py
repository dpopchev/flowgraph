"""The criterion of S-0183: fgraph context prints what a SessionStart hook reads, under a budget.

Run end to end on a record in a temporary directory, through run() of the package.
"""

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

WIDTH = 150
FILLER = "x" * 1000
QUESTIONS = 12
FIT = 5  # the questions a narrow budget holds


def on_day(argv: list[str], cwd: Path, day: int = 1) -> Outcome:
    """Run the command in cwd on the files of its record, on that day of January 2026."""
    return fgraph(argv, cwd, datetime(2026, 1, day, tzinfo=UTC))


def record(cwd: Path) -> None:
    """Fill cwd with a story, a settled question, a plain fact and twelve long open questions."""
    script: list[tuple[int, list[str]]] = [
        (1, ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]),
        (2, ["note", "S-0001", "--finding", "an old question", "--mark", "open"]),
        (
            3,
            [
                "note",
                "S-0001",
                "--decision",
                "it is settled",
                "--supersedes",
                "S-0001#1",
            ],
        ),
        (3, ["note", "S-0001", "--finding", "a plain fact"]),
    ]
    for number in range(1, QUESTIONS + 1):
        text = f"question {number:02d} {FILLER}"
        script.append((3 + number, ["note", "S-0001", "--finding", text, "--mark", "open"]))
    for day, argv in script:
        on_day(argv, cwd, day)


def closing(count: int) -> str:
    """The closing line that counts the live lines left out."""
    return f"... {count} more: fgraph knowledge --live\n"


def status_closing(count: int) -> str:
    """The closing line that counts the status lines left out."""
    return f"... {count} more status lines: fgraph status\n"


def cut_line(line: str) -> str:
    """One question as one line of at most 150 characters."""
    if len(line) <= WIDTH:
        return line
    return line[: WIDTH - 3] + "..."


@pytest.fixture(scope="module")
def cwd(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("context")
    record(path)
    return path


@pytest.fixture(scope="module")
def status(cwd: Path) -> Outcome:
    return on_day(["status"], cwd)


@pytest.fixture(scope="module")
def live(cwd: Path) -> Outcome:
    return on_day(["knowledge", "--live"], cwd)


@pytest.fixture(scope="module")
def questions(live: Outcome) -> list[str]:
    return [line for line in live.out.splitlines() if line.endswith("(open)")]


@pytest.fixture(scope="module")
def cut(questions: list[str]) -> list[str]:
    return [cut_line(line) for line in questions]


@pytest.fixture(scope="module")
def printed(cwd: Path) -> Outcome:
    return on_day(["context"], cwd)


@pytest.fixture(scope="module")
def narrow(cwd: Path, status: Outcome) -> Outcome:
    budget = len(status.out) + FIT * (WIDTH + 1) + len(closing(QUESTIONS + 2 - FIT))
    return on_day(["context", "--budget", str(budget)], cwd)


def body(out: str, status: Outcome) -> list[str]:
    """The lines after the status and before the last line."""
    return out.removeprefix(status.out).splitlines()[:-1]


class TestTheRecordTheContextReads:
    def test_status_exits_with_zero(self, status: Outcome) -> None:
        assert status.status == 0

    def test_live_holds_fourteen_lines(self, live: Outcome) -> None:
        assert len(live.out.splitlines()) == QUESTIONS + 2

    def test_the_questions_are_twelve(self, questions: list[str]) -> None:
        assert len(questions) == QUESTIONS

    def test_each_question_is_over_the_width(self, questions: list[str]) -> None:
        assert all(len(line) > WIDTH for line in questions)


class TestTheContextOfARecordUnderTheDefaultBudget:
    def test_context_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    def test_context_starts_with_the_status(self, printed: Outcome, status: Outcome) -> None:
        assert printed.out.startswith(status.out)

    def test_context_is_at_most_ten_thousand_characters(self, printed: Outcome) -> None:
        assert 0 < len(printed.out) <= 10_000

    def test_context_lists_the_twelve_questions_cut_newest_first(
        self, printed: Outcome, status: Outcome, cut: list[str]
    ) -> None:
        assert body(printed.out, status) == cut

    def test_each_question_line_is_at_most_the_width(
        self, printed: Outcome, status: Outcome
    ) -> None:
        lines = body(printed.out, status)
        assert lines and all(len(line) <= WIDTH for line in lines)

    def test_context_ends_with_the_two_live_lines_that_are_not_open(self, printed: Outcome) -> None:
        assert printed.out.splitlines()[-1] == closing(2).rstrip("\n")

    def test_a_superseded_line_is_not_in_the_context(self, printed: Outcome) -> None:
        assert printed.out != "" and "an old question" not in printed.out


class TestTheContextUnderANarrowBudget:
    def test_context_lists_the_first_five_questions(
        self, narrow: Outcome, status: Outcome, cut: list[str]
    ) -> None:
        assert body(narrow.out, status) == cut[:FIT]

    def test_context_is_at_most_the_budget(self, narrow: Outcome, status: Outcome) -> None:
        budget = len(status.out) + FIT * (WIDTH + 1) + len(closing(QUESTIONS + 2 - FIT))
        assert 0 < len(narrow.out) <= budget

    def test_context_ends_with_the_nine_lines_left_out(self, narrow: Outcome) -> None:
        assert narrow.out.splitlines()[-1] == closing(QUESTIONS + 2 - FIT).rstrip("\n")


class TestABudgetThatIsRefused:
    def test_a_budget_of_zero_is_refused_in_one_line(self, cwd: Path) -> None:
        refused = on_day(["context", "--budget", "0"], cwd)
        assert refused.err.splitlines()[-1] == (
            "fgraph: error: the budget is '0': give a whole number of 1 or more"
        )

    def test_a_budget_under_the_status_is_refused_naming_both_numbers(
        self, cwd: Path, status: Outcome
    ) -> None:
        headers = "".join(line for line in status.out.splitlines(True) if not line[:1].isspace())
        least = min(len(status.out), len(headers) + len(status_closing(1)))
        needed = least + len(closing(QUESTIONS + 2))
        refused = on_day(["context", "--budget", "10"], cwd)
        assert refused.err.splitlines()[-1] == (
            f"fgraph: error: the budget of 10 characters is under the {needed} the status "
            f"and its closing line take: give --budget {needed} or more"
        )


STORIES = 8


@pytest.fixture(scope="module")
def long_status(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
    path = tmp_path_factory.mktemp("long")
    for number in range(1, STORIES + 1):
        argv = ["add", "story", f"story number {number}", "--given", "a", "--when", "b"]
        on_day([*argv, "--then", "c"], path)
    return path, on_day(["status"], path)


@pytest.fixture(scope="module")
def over(long_status: tuple[Path, Outcome]) -> Outcome:
    path, status = long_status
    return on_day(["context", "--budget", str(len(status.out) - 20)], path)


class TestAStatusLongerThanTheBudget:
    def test_context_exits_with_zero(self, over: Outcome) -> None:
        assert over.status == 0

    def test_context_is_at_most_the_budget(
        self, over: Outcome, long_status: tuple[Path, Outcome]
    ) -> None:
        assert 0 < len(over.out) <= len(long_status[1].out) - 20

    def test_context_keeps_the_header_of_every_bucket(self, over: Outcome) -> None:
        headers = [line for line in over.out.splitlines() if not line[:1].isspace()]
        assert headers[:3] == ["Backlog (8)", "In Progress (0)", "Completed (0)"]

    def test_context_ends_with_the_count_of_the_status_lines_left_out(self, over: Outcome) -> None:
        last = over.out.splitlines()[-1]
        assert re.fullmatch(r"\.\.\. \d+ more status lines: fgraph status", last)
