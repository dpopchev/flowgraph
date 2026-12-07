"""The criterion of adding an Upkeep: `fgraph status` lists it under Backlog beside the Stories.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

ADD_STORY = [
    *("add", "story", "a title"),
    *("--given", "a state", "--when", "an action", "--then", "another"),
]
ADD_UPKEEP = [
    *("add", "upkeep", "an upkeep title"),
    *("--given", "a behavior", "--when", "it runs", "--then", "it still holds"),
]


class TestAnUpkeepAddedToARecordWithOneStory:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, ADD_STORY, ADD_UPKEEP)

    def test_add_exits_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_add_names_the_upkeep(self, added: Outcome) -> None:
        assert added.out == "added U-0001\n"

    def test_status_lists_it_under_backlog_beside_the_story(
        self, added: Outcome, tmp_path: Path
    ) -> None:
        assert fgraph(["status", "--backlog"], tmp_path).out == (
            "Backlog (2)\n"
            "  S-0001  []  a title\n"
            "  U-0001  []  an upkeep title\n"
            "In Progress (0)\n"
            "Completed (0)\n"
        )

    def test_show_lists_its_bucket_and_criterion(self, added: Outcome, tmp_path: Path) -> None:
        assert fgraph(["show", "U-0001"], tmp_path).out == (
            "U-0001  an upkeep title\n"
            "  bucket       backlog\n"
            "  given        a behavior\n"
            "  when         it runs\n"
            "  then         it still holds\n"
            "Tasks (0)\n"
        )


def test_a_second_upkeep_takes_the_next_id(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_UPKEEP, ADD_UPKEEP).out == "added U-0002\n"


def test_show_lists_the_description_of_an_upkeep(tmp_path: Path) -> None:
    outcome = runs(tmp_path, [*ADD_UPKEEP, "--description", "why"], ["show", "U-0001"])
    assert "  description  why\n" in outcome.out


@pytest.mark.parametrize(
    ("argvs", "error"),
    [
        ([[*ADD_UPKEEP[:-1], " "]], "then is empty"),
        ([["show", "U-0009"]], "no Upkeep U-0009 in the record"),
    ],
    ids=["blank-then", "unknown-upkeep"],
)
def test_a_refused_upkeep_exits_with_two_and_names_why(
    argvs: list[list[str]], error: str, tmp_path: Path
) -> None:
    outcome = runs(tmp_path, *argvs)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (2, f"fgraph: error: {error}")
