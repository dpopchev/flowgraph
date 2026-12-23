"""The page quotes the line each refusal of completing a Risk with no Task prints (U-0154).

The refusals run through the command on the files of a record in a temporary directory, as the
tests of tests/functional do (tests/functional/command.py). The sentence is read from
docs/reference.md with its line breaks as spaces: from its opening words to its last quotation.
"""

import re
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

REFERENCE = Path(__file__).parents[2] / "docs" / "reference.md"
OPENING = "No answer and no decision exits 2 with "
QUOTED = re.compile(r"`([^`]+)`")
PREFIX = "fgraph: error: "
RISK = (
    "add",
    "risk",
    "A carrier is late",
    "--trigger",
    "a parcel waits",
    "--impact",
    "a customer waits",
    "--response",
    "ship by two carriers",
)


def sentence() -> str:
    """The sentence of the page that says which line each refusal prints, as one line."""
    text = " ".join(REFERENCE.read_text(encoding="utf-8").split())
    start = text.find(OPENING)
    assert start >= 0, f"the page does not quote the refusal lines: {OPENING}"
    return text[start : text.index("`. ", start) + 1]


def printed(outcome: Outcome) -> str:
    """The line the command printed last, its error prefix left out."""
    return outcome.err.splitlines()[-1].removeprefix(PREFIX)


def test_the_page_quotes_the_line_each_refusal_of_a_risk_with_no_task_prints(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK)
    nothing = fgraph(("complete", "R-0001"), tmp_path)
    answer = fgraph(("complete", "R-0001", "--answer", "resolved"), tmp_path)
    decision = fgraph(("complete", "R-0001", "--decision", "the carrier changed"), tmp_path)
    assert [nothing.status, answer.status, decision.status] == [2, 2, 2]
    assert QUOTED.findall(sentence()) == [printed(nothing), printed(answer), printed(decision)]


def test_another_word_with_a_decision_prints_the_line_the_page_quotes_for_a_decision(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK)
    decision = fgraph(("complete", "R-0001", "--decision", "the carrier changed"), tmp_path)
    another = fgraph(
        ("complete", "R-0001", "--answer", "maybe", "--decision", "the carrier changed"), tmp_path
    )
    assert (another.status, printed(another)) == (2, printed(decision))
