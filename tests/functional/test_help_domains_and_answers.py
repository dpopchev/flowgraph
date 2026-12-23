"""The help of fgraph about and of fgraph complete (S-0401): --domains names the states, the
relations, the folders of text and the key about.regions; --answer names the four answers of a
Risk, the words its refusal lists, in the same order.

Run end to end through `fgraph` in a temporary directory, the Risk of the refusal filed first.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

RISK = (
    "add",
    "risk",
    "The printer runs out of paper",
    "--trigger",
    "the printer stops",
    "--impact",
    "no invoice is printed",
)
ANSWER = "the yes or no of a hypothesis, or one of its options"
FOUR = "resolved, mitigated, accepted or occurred"


def words(out: str) -> str:
    """The text a command prints, its line breaks folded into one space."""
    return " ".join(out.split())


def test_the_help_of_about_names_the_states_relations_folders_and_the_regions_key(
    tmp_path: Path,
) -> None:
    text = words(fgraph(("about", "--help"), tmp_path).out)
    assert (
        "its states with the command that runs each" in text,
        "what relates it to another term by a function or a field" in text,
        "a folder of text as its own domain" in text,
        "the regions of the key about.regions" in text,
    ) == (True, True, True, True)


def test_the_help_of_complete_names_the_four_answers_of_a_risk(tmp_path: Path) -> None:
    text = words(fgraph(("complete", "--help"), tmp_path).out)
    assert (ANSWER in text, f"a Risk takes {FOUR}" in text) == (True, True)


def test_a_risk_completed_with_another_word_is_refused_with_the_four_in_the_help_order(
    tmp_path: Path,
) -> None:
    runs(tmp_path, RISK)
    refused = fgraph(("complete", "R-0001", "--answer", "maybe", "--decision", "kept"), tmp_path)
    help_text = words(fgraph(("complete", "--help"), tmp_path).out)
    assert (refused.status, refused.out) == (2, "")
    assert (
        refused.err.splitlines()[-1]
        == f"fgraph: error: R-0001 is completed with its answer: {FOUR}"
    )
    assert f"a Risk takes {FOUR}" in help_text
