"""The criterion of S-0183: fgraph context prints what a SessionStart hook reads, under a budget.

Run end to end on a record in a temporary directory, through run() of the package.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0183: fgraph has no context command")

WIDTH = 150
FILLER = "x" * 1000
QUESTIONS = 12
FIT = 5  # the questions a narrow budget holds


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: list[str], cwd: Path, day: int = 1) -> Outcome:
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
            now=lambda: datetime(2026, 1, day, tzinfo=UTC),
        )
    except SystemExit as refused:  # argparse refuses what it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def record(cwd: Path) -> None:
    """Fill cwd with a story, a settled question, a plain fact and twelve long open questions."""
    script: list[tuple[int, list[str]]] = [
        (1, ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]),
        (2, ["note", "S-0001", "--finding", "an old question", "--open"]),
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
        script.append((3 + number, ["note", "S-0001", "--finding", text, "--open"]))
    for day, argv in script:
        fgraph(argv, cwd, day)


def closing(count: int) -> str:
    """The closing line that counts the live lines left out."""
    return f"... {count} more: fgraph knowledge --live\n"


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
    return fgraph(["status"], cwd)


@pytest.fixture(scope="module")
def live(cwd: Path) -> Outcome:
    return fgraph(["knowledge", "--live"], cwd)


@pytest.fixture(scope="module")
def questions(live: Outcome) -> list[str]:
    return [line for line in live.out.splitlines() if line.endswith("(open)")]


@pytest.fixture(scope="module")
def cut(questions: list[str]) -> list[str]:
    return [cut_line(line) for line in questions]


@pytest.fixture(scope="module")
def printed(cwd: Path) -> Outcome:
    return fgraph(["context"], cwd)


@pytest.fixture(scope="module")
def narrow(cwd: Path, status: Outcome) -> Outcome:
    budget = len(status.out) + FIT * (WIDTH + 1) + len(closing(QUESTIONS + 2 - FIT))
    return fgraph(["context", "--budget", str(budget)], cwd)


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
    @XFAIL
    def test_context_exits_with_zero(self, printed: Outcome) -> None:
        assert printed.status == 0

    @XFAIL
    def test_context_starts_with_the_status(self, printed: Outcome, status: Outcome) -> None:
        assert printed.out.startswith(status.out)

    @XFAIL
    def test_context_is_at_most_ten_thousand_characters(self, printed: Outcome) -> None:
        assert 0 < len(printed.out) <= 10_000

    @XFAIL
    def test_context_lists_the_twelve_questions_cut_newest_first(
        self, printed: Outcome, status: Outcome, cut: list[str]
    ) -> None:
        assert body(printed.out, status) == cut

    @XFAIL
    def test_each_question_line_is_at_most_the_width(
        self, printed: Outcome, status: Outcome
    ) -> None:
        lines = body(printed.out, status)
        assert lines and all(len(line) <= WIDTH for line in lines)

    @XFAIL
    def test_context_ends_with_the_two_live_lines_that_are_not_open(self, printed: Outcome) -> None:
        assert printed.out.splitlines()[-1] == closing(2).rstrip("\n")

    @XFAIL
    def test_a_superseded_line_is_not_in_the_context(self, printed: Outcome) -> None:
        assert printed.out != "" and "an old question" not in printed.out


class TestTheContextUnderANarrowBudget:
    @XFAIL
    def test_context_lists_the_first_five_questions(
        self, narrow: Outcome, status: Outcome, cut: list[str]
    ) -> None:
        assert body(narrow.out, status) == cut[:FIT]

    @XFAIL
    def test_context_is_at_most_the_budget(self, narrow: Outcome, status: Outcome) -> None:
        budget = len(status.out) + FIT * (WIDTH + 1) + len(closing(QUESTIONS + 2 - FIT))
        assert 0 < len(narrow.out) <= budget

    @XFAIL
    def test_context_ends_with_the_nine_lines_left_out(self, narrow: Outcome) -> None:
        assert narrow.out.splitlines()[-1] == closing(QUESTIONS + 2 - FIT).rstrip("\n")


class TestABudgetThatIsRefused:
    @XFAIL
    def test_a_budget_of_zero_is_refused_in_one_line(self, cwd: Path) -> None:
        refused = fgraph(["context", "--budget", "0"], cwd)
        assert refused.err.splitlines()[-1] == (
            "fgraph: error: the budget is '0': give a whole number of 1 or more"
        )

    @XFAIL
    def test_a_budget_under_the_status_is_refused_naming_both_numbers(
        self, cwd: Path, status: Outcome
    ) -> None:
        needed = len(status.out) + len(closing(QUESTIONS + 2))
        refused = fgraph(["context", "--budget", "10"], cwd)
        assert refused.err.splitlines()[-1] == (
            f"fgraph: error: the budget of 10 characters is under the {needed} the status "
            f"and its closing line take: give --budget {needed} or more"
        )
