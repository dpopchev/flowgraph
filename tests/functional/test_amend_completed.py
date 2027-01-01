"""The criterion of B-0268: a completed work item takes its terms by `fgraph amend`, no other part.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, Session, fgraph, files_of, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
SETUP = [
    ["add", "term", "widget", "--means", "a part that holds"],
    ["add", "story", "a title", *CRITERION],
    ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"],
    ["start", "S-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
    ["complete", "S-0001", "--commit", "abc1234"],
]
RISK = [
    ["add", "term", "widget", "--means", "a part that holds"],
    ["add", "risk", "It is refused", "--trigger", "t", "--impact", "i"],
    ["complete", "R-0001", "--answer", "resolved", "--decision", "the cause is gone"],
]
TAG = ["amend", "S-0001", "--about", "widget"]
UNTAG = ["amend", "S-0001", "--about", "none"]
REFUSED = "fgraph: error: S-0001 is completed already"


def held(record: Path, item: str) -> dict[str, Any]:
    """What the file of the record holds of the item of that id."""
    return tomllib.loads((record / ".fgraph" / "items" / f"{item}.toml").read_text("utf-8"))


def about_of(record: Path, item: str) -> list[str]:
    """The terms the file of the item of that id says it is about."""
    return held(record, item).get("about", [])


class TestACompletedStoryGivenATerm:
    @pytest.fixture
    def before(self, tmp_path: Path) -> dict[str, Any]:
        runs(tmp_path, *SETUP)
        return held(tmp_path, "S-0001")

    @pytest.fixture
    def tagged(self, before: dict[str, Any], tmp_path: Path) -> Outcome:
        return fgraph(TAG, tmp_path)

    def test_amend_prints_amended_and_exits_with_zero(self, tagged: Outcome) -> None:
        assert (tagged.status, tagged.out) == (0, "amended S-0001\n")

    def test_its_file_changes_in_the_terms_alone(
        self, before: dict[str, Any], tagged: Outcome, tmp_path: Path
    ) -> None:
        assert held(tmp_path, "S-0001") == {**before, "about": ["widget"]}

    def test_shortfall_lists_it_no_longer(self, tagged: Outcome, tmp_path: Path) -> None:
        assert "item-about-no-term (0)\n" in fgraph(["shortfall"], tmp_path).out


def test_about_none_takes_the_terms_of_a_completed_story_away(tmp_path: Path) -> None:
    runs(tmp_path, *SETUP, TAG)
    assert (fgraph(UNTAG, tmp_path).out, about_of(tmp_path, "S-0001")) == ("amended S-0001\n", [])


def test_a_completed_risk_takes_a_term(tmp_path: Path) -> None:
    runs(tmp_path, *RISK, ["amend", "R-0001", "--about", "widget"])
    assert about_of(tmp_path, "R-0001") == ["widget"]


def test_the_tool_amend_of_fgraph_mcp_gives_a_completed_story_its_term(tmp_path: Path) -> None:
    runs(tmp_path, *SETUP)
    reply = Session(tmp_path).request(
        "tools/call",
        {
            "name": "amend",
            "arguments": {"directory": str(tmp_path), "id": "S-0001", "about": ["widget"]},
        },
    )
    assert reply["result"]["content"][0]["text"] == "amended S-0001\n"


@pytest.mark.parametrize(
    "beside",
    [("--title", "another title"), ("--deviation", "a change")],
    ids=["a-title", "a-deviation"],
)
class TestATermBesideAnotherChange:
    @pytest.fixture
    def before(self, tmp_path: Path) -> dict[Path, str]:
        runs(tmp_path, *SETUP)
        return files_of(tmp_path / ".fgraph")

    def test_the_amend_is_refused(
        self, before: dict[Path, str], beside: tuple[str, str], tmp_path: Path
    ) -> None:
        outcome = fgraph([*TAG, *beside], tmp_path)
        assert (outcome.status, outcome.err.splitlines()[-1]) == (2, REFUSED)

    def test_nothing_is_written(
        self, before: dict[Path, str], beside: tuple[str, str], tmp_path: Path
    ) -> None:
        fgraph([*TAG, *beside], tmp_path)
        assert files_of(tmp_path / ".fgraph") == before


def test_a_story_in_backlog_is_given_a_term_as_before(tmp_path: Path) -> None:
    assert runs(tmp_path, *SETUP[:2], TAG).out == "amended S-0001\n"
