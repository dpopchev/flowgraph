"""The criterion of S-0261: fgraph context prints the first sentence of a standing line.

Run end to end on a record in a temporary directory, through run() of the package.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

LONG = "w" * 250


def on_day(argv: list[str], cwd: Path, day: int = 1) -> Outcome:
    """Run the command in cwd on the files of its record, on that day of January 2026."""
    return fgraph(argv, cwd, datetime(2026, 1, day, tzinfo=UTC))


def standing(text: str) -> list[str]:
    """The arguments of a note of a standing decision with that text."""
    return ["note", "S-0001", "--decision", text, "--mark", "standing"]


@pytest.fixture(scope="module")
def lines(tmp_path_factory: pytest.TempPathFactory) -> list[str]:
    cwd = tmp_path_factory.mktemp("sentence")
    on_day(["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"], cwd)
    on_day(standing("First rule. Second thing. Third thing."), cwd, 2)
    on_day(standing("A short one."), cwd, 3)
    on_day(standing(LONG + ". Later sentence."), cwd, 4)
    return on_day(["context"], cwd, 5).out.splitlines()


class TestTheContextOfAStandingLineOfSeveralSentences:
    def test_the_first_sentence_is_printed(self, lines: list[str]) -> None:
        assert "S-0001#1  no file  no term  First rule." in lines

    def test_a_line_of_one_short_sentence_is_printed_whole(self, lines: list[str]) -> None:
        assert "S-0001#2  no file  no term  A short one." in lines

    def test_a_first_sentence_of_250_is_cut_to_200_with_its_three_dots(
        self, lines: list[str]
    ) -> None:
        assert "S-0001#3  no file  no term  " + "w" * 197 + "..." in lines

    def test_no_later_sentence_is_printed(self, lines: list[str]) -> None:
        assert not any("Later sentence" in line or "Second thing" in line for line in lines)
