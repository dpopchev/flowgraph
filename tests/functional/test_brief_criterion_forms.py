"""The criterion of S-0254: fgraph brief of a Story stated in invariants or cases prints it.

On a record made by fgraph init, a Story stated in invariants and a Story stated in cases are
added; `fgraph brief` prints each as `fgraph show` does, its JSON holds the invariants or the cases
as a list, and neither output nor error output holds a [WARN] line. Run end to end on a record in a
temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD_INVARIANTS = [
    *("add", "story", "an invariants title", "--given", "a state", "--when", "an action"),
    *("--invariant", "one invariant", "--invariant", "another invariant"),
]
ADD_CASES = [
    *("add", "story", "a cases title", "--given", "a state", "--when", "an action"),
    *("--case", "an input=>an output", "--case", "a second input=>a second output"),
]
INVARIANTS_BRIEFED = "  invariant 1  one invariant\n  invariant 2  another invariant\n"
CASES_BRIEFED = (
    "  case 1       an input => an output\n  case 2       a second input => a second output\n"
)
INVARIANTS = ["one invariant", "another invariant"]
CASES = [
    {"input": "an input", "output": "an output"},
    {"input": "a second input", "output": "a second output"},
]


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A record of S-0001 stated in invariants and S-0002 stated in cases."""
    path = tmp_path_factory.mktemp("brief_forms")
    fgraph(ADD_INVARIANTS, path)
    fgraph(ADD_CASES, path)
    return path


def _brief(item: str, path: Path, *extra: str) -> Outcome:
    """The outcome of fgraph brief of an item on the record, with any extra option."""
    return fgraph(["brief", item, *extra], path)


def _json(item: str, path: Path) -> Any:
    """The JSON document fgraph brief prints for an item on the record."""
    return json.loads(_brief(item, path, "--format", "json").out)


def test_brief_of_a_story_stated_in_invariants_exits_0(recorded: Path) -> None:
    assert _brief("S-0001", recorded).status == 0


def test_brief_prints_each_invariant_on_a_line_of_its_own(recorded: Path) -> None:
    assert INVARIANTS_BRIEFED in _brief("S-0001", recorded).out


def test_brief_of_a_story_stated_in_invariants_prints_no_warning(recorded: Path) -> None:
    briefed = _brief("S-0001", recorded)
    assert "[WARN]" not in briefed.out + briefed.err


def test_brief_json_of_a_story_stated_in_invariants_exits_0(recorded: Path) -> None:
    assert _brief("S-0001", recorded, "--format", "json").status == 0


def test_brief_json_holds_the_invariants_as_a_list(recorded: Path) -> None:
    assert _json("S-0001", recorded)["criterion"]["invariants"] == INVARIANTS


def test_brief_json_of_a_story_stated_in_invariants_prints_no_warning(recorded: Path) -> None:
    briefed = _brief("S-0001", recorded, "--format", "json")
    assert "[WARN]" not in briefed.out + briefed.err


def test_brief_of_a_story_stated_in_cases_exits_0(recorded: Path) -> None:
    assert _brief("S-0002", recorded).status == 0


def test_brief_prints_each_case_on_a_line_of_its_own(recorded: Path) -> None:
    assert CASES_BRIEFED in _brief("S-0002", recorded).out


def test_brief_of_a_story_stated_in_cases_prints_no_warning(recorded: Path) -> None:
    briefed = _brief("S-0002", recorded)
    assert "[WARN]" not in briefed.out + briefed.err


def test_brief_json_of_a_story_stated_in_cases_exits_0(recorded: Path) -> None:
    assert _brief("S-0002", recorded, "--format", "json").status == 0


def test_brief_json_holds_the_cases_as_a_list(recorded: Path) -> None:
    assert _json("S-0002", recorded)["criterion"]["cases"] == CASES


def test_brief_json_of_a_story_stated_in_cases_prints_no_warning(recorded: Path) -> None:
    briefed = _brief("S-0002", recorded, "--format", "json")
    assert "[WARN]" not in briefed.out + briefed.err
