"""A work item removed with --about or --governs keeps its reason as a decision line.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADDED = [
    ["add", "term", "gate", "--means", "the check before a landing"],
    ["add", "story", "a story title", *CRITERION],
]
REMOVE = ["remove", "S-0001", "--reason", "run by hand: nothing to fix"]
WITH_OPTIONS = [*REMOVE, "--about", "gate", "--governs", "src/a.py"]


class TestAWorkItemRemovedWithATermAndAFile:
    @pytest.fixture
    def removed(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, *ADDED, WITH_OPTIONS)

    def test_remove_exits_with_zero(self, removed: Outcome) -> None:
        assert removed.status == 0

    def test_knowledge_about_the_term_lists_the_line_under_its_ref(
        self, removed: Outcome, tmp_path: Path
    ) -> None:
        assert "S-0001#1" in fgraph(["knowledge", "--about", "gate"], tmp_path).out

    def test_show_of_the_ref_prints_the_reason_with_its_file(
        self, removed: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001#1"], tmp_path).out
        assert "run by hand: nothing to fix" in shown and "src/a.py" in shown


def test_a_removal_with_neither_option_keeps_no_line(tmp_path: Path) -> None:
    runs(tmp_path, *ADDED, REMOVE)
    assert fgraph(["show", "S-0001#1"], tmp_path).status == 2


def test_an_unknown_term_is_refused_with_status_2(tmp_path: Path) -> None:
    assert runs(tmp_path, *ADDED, [*REMOVE, "--about", "nothing"]).status == 2


def test_an_option_without_a_reason_is_refused_with_status_2(tmp_path: Path) -> None:
    outcome = runs(tmp_path, *ADDED, ["remove", "S-0001", "--about", "gate"])
    assert outcome.status == 2


def test_an_option_on_a_term_is_refused_with_status_2(tmp_path: Path) -> None:
    outcome = runs(tmp_path, *ADDED, ["remove", "gate", "--reason", "gone", "--about", "gate"])
    assert outcome.status == 2


def test_an_option_on_a_feature_is_refused_with_status_2(tmp_path: Path) -> None:
    feature = ["add", "feature", "a feature title", "--criterion", "a criterion"]
    outcome = runs(tmp_path, *ADDED, feature, ["remove", "F-0001", *WITH_OPTIONS[2:]])
    assert outcome.status == 2


def test_a_refused_removal_writes_nothing(tmp_path: Path) -> None:
    runs(tmp_path, *ADDED, [*REMOVE, "--about", "nothing"])
    assert "removed" not in fgraph(["show", "S-0001"], tmp_path).out.lower()
