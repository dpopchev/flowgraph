"""The criterion of S-0252: a Story stated in cases is shown, each case on a line of its own.

On a record made by fgraph init, `fgraph add story TITLE --given G --when W --case 'a=>b' --case
'c=>d'` adds the Story; `fgraph show` and `fgraph brief` print its Given, its When and each case
as its input and its output on a line of its own, and with --format json hold the cases as a list
of input and output, null for a Story that states none. Run end to end on a record in a temporary
directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

ADD = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--case", "one input=>one output", "--case", "an input => an output"),
]
ADD_SCENARIO = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--then", "another state"),
]
SHOWN = (
    "  given        a state\n"
    "  when         an action\n"
    "  case 1       one input => one output\n"
    "  case 2       an input => an output\n"
    "Tasks (0)\n"
)
CASES = [
    {"input": "one input", "output": "one output"},
    {"input": "an input", "output": "an output"},
]


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A record of S-0001 stated in cases and S-0002 stated as one state."""
    path = tmp_path_factory.mktemp("cases")
    fgraph(ADD, path)
    fgraph(ADD_SCENARIO, path)
    return path


def _json(argv: list[str], path: Path) -> Any:
    """The JSON document the command prints in the record."""
    return json.loads(fgraph(argv, path).out)


def test_show_prints_the_given_the_when_and_each_case_on_a_line_of_its_own(
    recorded: Path,
) -> None:
    assert fgraph(["show", "S-0001"], recorded).out.endswith(SHOWN)


def test_show_json_holds_the_cases_as_a_list_of_input_and_output(recorded: Path) -> None:
    shown = _json(["show", "S-0001", "--format", "json"], recorded)
    assert shown["criterion"]["cases"] == CASES


def test_show_json_of_a_story_stated_as_one_state_holds_no_cases(recorded: Path) -> None:
    shown = _json(["show", "S-0002", "--format", "json"], recorded)
    assert shown["criterion"]["cases"] is None


def test_brief_prints_each_case_on_a_line_of_its_own(recorded: Path) -> None:
    assert "  case 1       one input => one output\n  case 2       an input => an output\n" in (
        fgraph(["brief", "S-0001"], recorded).out
    )


def test_brief_json_holds_the_cases_as_a_list_of_input_and_output(recorded: Path) -> None:
    briefed = _json(["brief", "S-0001", "--format", "json"], recorded)
    assert briefed["criterion"]["cases"] == CASES


def test_brief_json_of_a_story_stated_as_one_state_holds_no_cases(recorded: Path) -> None:
    briefed = _json(["brief", "S-0002", "--format", "json"], recorded)
    assert briefed["criterion"]["cases"] is None
