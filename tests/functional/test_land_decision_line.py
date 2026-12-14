"""The decision of a Spike completed with --about and --governs is kept as a standing line.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = pytest.mark.functional

STARTED = [
    ["add", "term", "index", "--means", "a store beside the record"],
    [
        "add",
        "spike",
        "a spike title",
        "--hypothesis",
        "Is an index built?",
        "--description",
        "falsified by: x\nbudget: one run",
    ],
    ["add", "task", "a task title", "--parent", "Q-0001", "--output", "an output"],
    ["start", "Q-0001"],
    ["start", "T-0001"],
    ["complete", "T-0001", "--commit", "abc1234"],
]
DECIDED = [
    *("complete", "Q-0001", "--commit", "def5678", "--decision", "no index is built"),
    *("--answer", "no"),
]
WITH_OPTIONS = [*DECIDED, "--about", "index", "--governs", "src/index.py"]


class TestASpikeCompletedWithATermAndAFileItGoverns:
    @pytest.fixture
    def completed(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, *STARTED, WITH_OPTIONS)

    def test_complete_exits_with_zero(self, completed: Outcome) -> None:
        assert completed.status == 0

    def test_knowledge_about_the_term_lists_the_line_under_its_ref(
        self, completed: Outcome, tmp_path: Path
    ) -> None:
        listed = fgraph(["knowledge", "--about", "index"], tmp_path).out
        assert "Q-0001#1" in listed

    def test_show_of_the_ref_prints_the_line_standing_with_its_file(
        self, completed: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "Q-0001#1"], tmp_path).out
        assert (
            "no index is built (answer no)" in shown
            and "standing" in shown
            and "src/index.py" in shown
        )


def test_a_spike_completed_with_no_option_keeps_its_line_about_no_term(tmp_path: Path) -> None:
    runs(tmp_path, *STARTED, DECIDED)
    assert "no index is built (answer no)" in fgraph(["show", "Q-0001#1"], tmp_path).out


def test_an_unknown_term_is_refused_with_status_2(tmp_path: Path) -> None:
    outcome = runs(tmp_path, *STARTED, [*DECIDED, "--about", "nothing"])
    assert outcome.status == 2


def test_a_term_without_a_decision_is_refused_with_status_2(tmp_path: Path) -> None:
    outcome = runs(
        tmp_path, *STARTED, ["complete", "Q-0001", "--commit", "def5678", "--about", "index"]
    )
    assert outcome.status == 2
