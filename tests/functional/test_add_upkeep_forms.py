"""The forms of an Upkeep: its Then stated in rules or in cases, as the Story takes them.

On a record made by fgraph init, `fgraph add upkeep TITLE --given G --when W --rule R1 --rule R2`
adds the Upkeep, and `fgraph show` prints its rules as it prints those of a Story. Run end to end
on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

BASE = ["--given", "a behavior", "--when", "it runs"]
RULES = ["--rule", "one rule", "--rule", "another rule"]
CASES = ["--case", "a=>b", "--case", "c=>d"]


def body(out: str) -> str:
    """The lines of a show after its heading line."""
    return out.split("\n", 1)[1]


@pytest.mark.parametrize("form", [RULES, CASES], ids=["rules", "cases"])
def test_an_upkeep_stated_in_one_form_is_added(tmp_path: Path, form: list[str]) -> None:
    added = fgraph(["add", "upkeep", "an upkeep title", *BASE, *form], tmp_path)
    assert (added.status, added.out) == (0, "added U-0001\n")


@pytest.mark.parametrize("form", [RULES, CASES], ids=["rules", "cases"])
def test_show_prints_an_upkeep_as_it_prints_a_story(tmp_path: Path, form: list[str]) -> None:
    story = ["add", "story", "a title", *BASE, *form]
    upkeep = ["add", "upkeep", "an upkeep title", *BASE, *form]
    runs(tmp_path, story, upkeep)
    shown_story = fgraph(["show", "S-0001"], tmp_path)
    shown_upkeep = fgraph(["show", "U-0001"], tmp_path)
    assert shown_upkeep.status == 0
    assert body(shown_upkeep.out) == body(shown_story.out)


def test_one_rule_is_refused(tmp_path: Path) -> None:
    refused: Outcome = fgraph(
        ["add", "upkeep", "an upkeep title", *BASE, "--rule", "one rule"], tmp_path
    )
    assert refused.status == 2
    assert "a Then stated in rules takes 2 rules or more, not 1" in refused.err


def test_then_beside_rules_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    refused = fgraph(
        ["add", "upkeep", "an upkeep title", *BASE, "--then", "another", *RULES], tmp_path
    )
    assert refused.status == 2
    assert "not allowed with argument --then" in capsys.readouterr().err


def test_no_form_is_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    refused = fgraph(["add", "upkeep", "an upkeep title", *BASE], tmp_path)
    assert refused.status == 2
    assert "one of the arguments --then --rule --case is required" in capsys.readouterr().err
