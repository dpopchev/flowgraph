"""The criterion of B-0274: a completed Feature takes its terms by `fgraph amend`, no other part.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.functional.command import Outcome, fgraph, files_of, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_UNDER = ["add", "story", "a title", *CRITERION, "--parent", "F-0001"]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
ADD_TERM = ["add", "term", "widget", "--means", "a part that holds"]
COMPLETED = (
    ADD_TERM,
    ADD_FEATURE,
    ADD_UNDER,
    ADD_TASK,
    ["start", "F-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
    ["complete", "S-0001", "--commit", "abc1234"],
)
TAG = ["amend", "F-0001", "--about", "widget"]
UNTAG = ["amend", "F-0001", "--about", "none"]
REFUSED = "fgraph: error: F-0001 is completed already"


def held(record: Path, item: str) -> dict[str, Any]:
    """What the file of the item of that id in the record holds."""
    return tomllib.loads((record / ".fgraph" / "items" / f"{item}.toml").read_text("utf-8"))


def about_of(record: Path, item: str) -> list[str]:
    """The terms the file of the item of that id says it is about."""
    return held(record, item).get("about", [])


class TestACompletedFeatureGivenATerm:
    @pytest.fixture
    def before(self, tmp_path: Path) -> dict[str, Any]:
        runs(tmp_path, *COMPLETED)
        return held(tmp_path, "F-0001")

    @pytest.fixture
    def tagged(self, before: dict[str, Any], tmp_path: Path) -> Outcome:
        return fgraph(TAG, tmp_path)

    def test_amend_prints_amended_and_exits_with_zero(self, tagged: Outcome) -> None:
        assert (tagged.status, tagged.out) == (0, "amended F-0001\n")

    def test_its_file_changes_in_the_terms_alone(
        self, before: dict[str, Any], tagged: Outcome, tmp_path: Path
    ) -> None:
        assert held(tmp_path, "F-0001") == {**before, "about": ["widget"]}

    def test_shortfall_lists_it_no_longer(self, tagged: Outcome, tmp_path: Path) -> None:
        assert "F-0001" not in fgraph(["shortfall"], tmp_path).out


def test_about_none_takes_the_terms_of_a_completed_feature_away(tmp_path: Path) -> None:
    runs(tmp_path, *COMPLETED, TAG)
    assert (fgraph(UNTAG, tmp_path).out, about_of(tmp_path, "F-0001")) == (
        "amended F-0001\n",
        [],
    )


@pytest.mark.parametrize(
    "beside",
    [
        ("--title", "another title"),
        ("--description", "a description"),
        ("--criterion", "a new one"),
        ("--deviation", "a change"),
    ],
    ids=["a-title", "a-description", "a-criterion", "a-deviation"],
)
class TestATermBesideAnotherChange:
    @pytest.fixture
    def before(self, tmp_path: Path) -> dict[Path, str]:
        runs(tmp_path, *COMPLETED)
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


def test_a_removed_feature_is_refused_as_removed_and_not_as_completed(tmp_path: Path) -> None:
    removed = [ADD_TERM, ADD_FEATURE, ["remove", "F-0001", "--reason", "not needed"]]
    refused = runs(tmp_path, *removed, TAG)
    assert (refused.status, refused.err.splitlines()[-1]) == (
        2,
        "fgraph: error: F-0001 is removed already",
    )


def test_a_feature_in_backlog_is_given_a_term_as_before(tmp_path: Path) -> None:
    assert runs(tmp_path, ADD_TERM, ADD_FEATURE, TAG).out == "amended F-0001\n"
