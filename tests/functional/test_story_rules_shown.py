"""The criterion of S-0251: a Story stated in rules is added and shown, each rule on its own line.

On a record made by fgraph init, `fgraph add story TITLE --given G --when W --rule R1 --rule R2`
adds the Story; `fgraph show` prints its Given, its When and each rule on a line of its own, and
with --format json holds the rules as a list. Run end to end on a record in a temporary
directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--rule", "one rule", "--rule", "another rule\nover two lines"),
]
ADD_SCENARIO = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--then", "another state"),
]
SHOWN = (
    "  given        a state\n"
    "  when         an action\n"
    "  rule 1       one rule\n"
    "  rule 2       another rule\n"
    "               over two lines\n"
    "Tasks (0)\n"
)
RULES = ["one rule", "another rule\nover two lines"]


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
    """A record of S-0001 stated in rules and S-0002 stated as one state, and the add of S-0001."""
    path = tmp_path_factory.mktemp("rules")
    added = fgraph(ADD, path)
    fgraph(ADD_SCENARIO, path)
    return path, added


def _json(argv: list[str], path: Path) -> Any:
    """The JSON document the command prints in the record."""
    return json.loads(fgraph(argv, path).out)


def test_the_story_is_added(recorded: tuple[Path, Outcome]) -> None:
    assert (recorded[1].status, recorded[1].out) == (0, "added S-0001\n")


def test_show_prints_the_given_the_when_and_each_rule_on_a_line_of_its_own(
    recorded: tuple[Path, Outcome],
) -> None:
    assert fgraph(["show", "S-0001"], recorded[0]).out.endswith(SHOWN)


def test_show_json_holds_the_rules_as_a_list(recorded: tuple[Path, Outcome]) -> None:
    shown = _json(["show", "S-0001", "--format", "json"], recorded[0])
    assert shown["criterion"]["rules"] == RULES


def test_show_json_of_a_story_stated_as_one_state_holds_no_rules(
    recorded: tuple[Path, Outcome],
) -> None:
    shown = _json(["show", "S-0002", "--format", "json"], recorded[0])
    assert shown["criterion"]["rules"] is None


def test_brief_prints_each_rule_on_a_line_of_its_own(recorded: tuple[Path, Outcome]) -> None:
    assert "  rule 1       one rule\n  rule 2       another rule\n" in (
        fgraph(["brief", "S-0001"], recorded[0]).out
    )


def test_brief_json_holds_the_rules_as_a_list(recorded: tuple[Path, Outcome]) -> None:
    briefed = _json(["brief", "S-0001", "--format", "json"], recorded[0])
    assert briefed["criterion"]["rules"] == RULES
