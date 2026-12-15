"""The criterion of B-0190: the meaning of a term of the process is reworded, its name and side kept.

Run in process on a record in a temporary directory, through tests/functional/command.py, with no
git process started (F-0047#1). The four tests marked xfail fail until the amend is taken; the
four refusals stay.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

MEANING = "A line noted on an item, never amended."
REWORDED = "A line noted on an item, never amended but for its side."
ADD = ["add", "term", "knowledge-line", "--means", MEANING]
AMEND = ["amend", "knowledge-line", "--means", REWORDED]
WARNING = (
    "fgraph: warning: knowledge-line is a term of the process: it cannot be removed or renamed, "
    "and it stays on the side of the process\n"
)


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of the test holding the term of the process knowledge-line."""
    fgraph(ADD, tmp_path)
    return tmp_path


class TestTheMeaningOfAProcessTermAmended:
    @pytest.fixture
    def amended(self, record: Path) -> Outcome:
        return fgraph(AMEND, record)

    @pytest.mark.xfail(strict=True)
    def test_amend_exits_with_zero(self, amended: Outcome) -> None:
        assert amended.status == 0

    @pytest.mark.xfail(strict=True)
    def test_amend_says_the_term_is_amended(self, amended: Outcome) -> None:
        assert amended.out == "amended knowledge-line\n"

    @pytest.mark.xfail(strict=True)
    def test_terms_lists_the_reworded_meaning(self, amended: Outcome, record: Path) -> None:
        assert f"  knowledge-line  {REWORDED}\n" in fgraph(["terms"], record).out


class TestTheWarningOfAProcessTermAdded:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return fgraph(ADD, tmp_path)

    @pytest.mark.xfail(strict=True)
    def test_add_warns_with_the_new_words_on_stderr(self, added: Outcome) -> None:
        assert added.err == WARNING


class TestTheNameAndTheSideOfAProcessTermStay:
    def test_a_rename_is_refused(self, record: Path) -> None:
        outcome = fgraph(["amend", "knowledge-line", "--name", "knowledge-note"], record)
        assert last_error(outcome) == (
            2,
            "fgraph: error: knowledge-line cannot be renamed: it is a term of the process",
        )

    def test_a_change_of_side_is_refused(self, record: Path) -> None:
        outcome = fgraph(["amend", "knowledge-line", "--side", "project"], record)
        assert last_error(outcome) == (
            2,
            "fgraph: error: knowledge-line cannot be put on a side: it is a term of the process",
        )

    def test_a_removal_is_refused(self, record: Path) -> None:
        outcome = fgraph(["remove", "knowledge-line", "--reason", "gone"], record)
        assert last_error(outcome) == (
            2,
            "fgraph: error: knowledge-line cannot be removed: it is a term of the process",
        )

    def test_a_meaning_beside_a_name_is_refused(self, record: Path) -> None:
        outcome = fgraph(
            ["amend", "knowledge-line", "--name", "knowledge-note", "--means", REWORDED], record
        )
        assert last_error(outcome) == (
            2,
            "fgraph: error: knowledge-line has no --means: --name renames a term alone",
        )
