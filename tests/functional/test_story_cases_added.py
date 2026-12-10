"""The add of S-0252: `fgraph add story --case` files a Story stated in cases.

On a record made by fgraph init, `fgraph add story TITLE --given G --when W --case 'a=>b' --case
'c=>d'` adds the Story, its file holds the cases as tables of input and output, and the commands
that read the record exit 0 on it. Run end to end on a record in a temporary directory.
"""

import tomllib
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

ADD = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--case", "one input=>one output", "--case", "an input => an output"),
]
ADD_ONE = [
    *("add", "story", "a title", "--given", "a state", "--when", "an action"),
    *("--case", "one input=>one output"),
]
ADD_BOTH = [*ADD, "--then", "another state"]


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Outcome]:
    """A record holding S-0001 stated in cases, and the add of it."""
    path = tmp_path_factory.mktemp("cases")
    return path, fgraph(ADD, path)


def test_the_story_is_added(recorded: tuple[Path, Outcome]) -> None:
    assert (recorded[1].status, recorded[1].out) == (0, "added S-0001\n")


def test_its_file_holds_the_cases_beside_given_and_when(
    recorded: tuple[Path, Outcome],
) -> None:
    held = tomllib.loads((recorded[0] / ".fgraph" / "items" / "S-0001.toml").read_text("utf-8"))
    assert held["criterion"] == {
        "given": "a state",
        "when": "an action",
        "cases": [
            {"input": "one input", "output": "one output"},
            {"input": "an input", "output": "an output"},
        ],
    }


@pytest.mark.parametrize("argv", [["show", "S-0001"], ["status"], ["brief", "S-0001"]])
def test_a_command_that_reads_the_record_exits_0(
    argv: list[str], recorded: tuple[Path, Outcome]
) -> None:
    assert fgraph(argv, recorded[0]).status == 0


def test_one_case_alone_is_refused_and_files_nothing(tmp_path: Path) -> None:
    status = fgraph(ADD_ONE, tmp_path).status
    assert (status, (tmp_path / ".fgraph" / "items" / "S-0001.toml").exists()) == (2, False)


def test_a_case_beside_a_then_is_refused_with_exit_2(tmp_path: Path) -> None:
    assert fgraph(ADD_BOTH, tmp_path).status == 2
