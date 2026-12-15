"""The criterion of completing a Spike: `fgraph show` prints the decision under its hypothesis.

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
ADD_SPIKE = [
    *("add", "spike", "a spike title"),
    *("--hypothesis", "Can one file per item hold the record?"),
    *("--description", "falsified by: the check fails\nbudget: one run"),
]
ADD_TASK = ["add", "task", "a task title", "--parent", "Q-0001", "--output", "an output"]
STARTED = [ADD_SPIKE, ADD_TASK, ["start", "Q-0001"], ["start", "T-0001"]]
TASK_DONE = ["complete", "T-0001", "--commit", "abc1234"]
SPIKE_DONE = [
    *("complete", "Q-0001", "--commit", "def5678"),
    *("--decision", "yes: one file per work item, its Tasks inside"),
    *("--answer", "yes"),
]


class TestAStartedSpikeWhoseTaskIsCompletedCompletedWithACommitAndItsDecision:
    @pytest.fixture
    def completed(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, *STARTED, TASK_DONE, SPIKE_DONE)

    def test_complete_exits_with_zero(self, completed: Outcome) -> None:
        assert completed.status == 0

    def test_complete_names_the_spike_and_its_commit(self, completed: Outcome) -> None:
        assert completed.out == "completed Q-0001 at def5678\n"

    def test_show_prints_the_decision_once_under_its_knowledge_line(
        self, completed: Outcome, tmp_path: Path
    ) -> None:
        lines = fgraph(["show", "Q-0001"], tmp_path).out.splitlines()
        assert lines[:7] == [
            "Q-0001  a spike title",
            "  bucket       completed",
            "  commit       def5678",
            "  description  falsified by: the check fails",
            "               budget: one run",
            "  hypothesis   Can one file per item hold the record?",
            "  answer       yes",
        ]

    def test_show_holds_the_decision_on_one_line_only(
        self, completed: Outcome, tmp_path: Path
    ) -> None:
        lines = fgraph(["show", "Q-0001"], tmp_path).out.splitlines()
        assert len([line for line in lines if "yes: one file per work item" in line]) == 1

    def test_status_lists_it_under_completed_with_its_commit(
        self, completed: Outcome, tmp_path: Path
    ) -> None:
        assert fgraph(["status"], tmp_path).out == (
            "Backlog (0)\nIn Progress (0)\nCompleted (1)\n  Q-0001  def5678  a spike title\n"
        )


def test_a_spike_in_backlog_is_shown_with_its_hypothesis_alone(tmp_path: Path) -> None:
    runs(tmp_path, ADD_STORY, ADD_SPIKE)
    assert fgraph(["show", "Q-0001"], tmp_path).out == (
        "Q-0001  a spike title\n"
        "  bucket       backlog\n"
        "  description  falsified by: the check fails\n"
        "               budget: one run\n"
        "  hypothesis   Can one file per item hold the record?\n"
        "Tasks (0)\n"
    )


def test_the_hypothesis_of_a_spike_is_amended(tmp_path: Path) -> None:
    runs(tmp_path, ADD_SPIKE, ["amend", "Q-0001", "--hypothesis", "Can one file hold it?"])
    assert fgraph(["show", "Q-0001"], tmp_path).out.splitlines()[4] == (
        "  hypothesis   Can one file hold it?"
    )


@pytest.mark.parametrize(
    ("argvs", "error"),
    [
        (
            [
                [
                    "add",
                    "spike",
                    "a spike title",
                    "--hypothesis",
                    " ",
                    "--description",
                    "falsified by: the check fails\nbudget: one run",
                ]
            ],
            "hypothesis is empty",
        ),
        (
            [*STARTED, TASK_DONE, ["complete", "Q-0001", "--commit", "def5678"]],
            "Q-0001 is completed with its decision: it states a hypothesis",
        ),
        (
            [*STARTED, TASK_DONE, [*SPIKE_DONE[:4], "--decision", " "]],
            "decision is empty",
        ),
        (
            [*STARTED, [*TASK_DONE, "--decision", "yes"]],
            "T-0001 takes no decision: only a Spike or a Risk is completed with one",
        ),
        (
            [ADD_STORY, ["amend", "S-0001", "--hypothesis", "Can it?"]],
            "S-0001 has no hypothesis, options or measures: it states a Given / When / Then",
        ),
        (
            [ADD_SPIKE, ["amend", "Q-0001", "--given", "a state"]],
            "Q-0001 has no given, when or then: it states a hypothesis",
        ),
    ],
    ids=[
        "blank-hypothesis",
        "no-decision",
        "blank-decision",
        "decision-on-a-task",
        "hypothesis-on-a-story",
        "given-on-a-spike",
    ],
)
def test_a_spike_refused_exits_with_two_and_names_why(
    argvs: list[list[str]], error: str, tmp_path: Path
) -> None:
    outcome = runs(tmp_path, *argvs)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [f"fgraph: error: {error}"])


def test_a_story_completed_with_a_decision_is_refused(tmp_path: Path) -> None:
    task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
    done = ["complete", "S-0001", "--commit", "def5678", "--decision", "yes"]
    outcome = runs(
        tmp_path, ADD_STORY, task, ["start", "S-0001"], ["start", "T-0001"], TASK_DONE, done
    )
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (
        2,
        ["fgraph: error: S-0001 takes no decision: only a Spike or a Risk is completed with one"],
    )
