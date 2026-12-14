"""The side a term file holds is read by every list of terms: terms, context and shortfall.

Run in process on a record in a temporary directory whose term file of sprint is written with the
key side = "process", since no command writes it until the option --side of amend.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

SPRINT = ["add", "term", "sprint", "--means", "a stretch of work"]
CHURN = ["add", "term", "churn", "--means", "a customer who left"]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    """A record of the terms churn and sprint, the file of sprint holding side = "process"."""
    for argv in (CHURN, SPRINT):
        fgraph(argv, tmp_path)
    path = tmp_path / ".fgraph" / "terms" / "sprint.toml"
    path.write_text(path.read_text(encoding="utf-8") + 'side = "process"\n', encoding="utf-8")
    return tmp_path


def test_terms_lists_it_under_the_process(record: Path) -> None:
    assert fgraph(["terms"], record).out == (
        "project (1)\n  churn  a customer who left\nprocess (1)\n  sprint  a stretch of work\n"
    )


def test_terms_as_json_gives_it_the_process(record: Path) -> None:
    listed = json.loads(fgraph(["terms", "--format", "json"], record).out)
    assert {each["name"]: each["side"] for each in listed} == {
        "churn": "project",
        "sprint": "process",
    }


def test_context_lists_it_on_its_line_of_the_process(record: Path) -> None:
    lines = fgraph(["context"], record).out.splitlines()
    assert ("project: churn" in lines, "process: sprint" in lines) == (True, True)


def shortfall(record: Path) -> Outcome:
    """The run of fgraph shortfall on the record."""
    return fgraph(["shortfall"], record)


def test_shortfall_leaves_it_out_of_the_terms_nothing_is_about(record: Path) -> None:
    section = shortfall(record).out.split("term-nothing-is-about")[1].split("standing-line")[0]
    assert section == " (1)\n  churn  a customer who left\n"


def test_shortfall_lists_the_term_of_the_project_still(record: Path) -> None:
    assert "  churn  a customer who left\n" in shortfall(record).out
