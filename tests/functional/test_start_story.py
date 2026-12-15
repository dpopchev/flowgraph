"""The criterion of starting a Story: once started, `fgraph status` lists it under InProgress.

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
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]


class TestAStoryInBacklogWithOneTaskStarted:
    @pytest.fixture
    def started(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, ADD_STORY, ADD_TASK, ["start", "S-0001"])

    def test_start_exits_with_zero(self, started: Outcome) -> None:
        assert started.status == 0

    def test_start_names_the_story(self, started: Outcome) -> None:
        assert started.out == "started S-0001\n"

    def test_status_lists_it_under_in_progress(self, started: Outcome, tmp_path: Path) -> None:
        assert fgraph(["status"], tmp_path).out == (
            "Backlog (0)\nIn Progress (1)\n  S-0001  0/1 T  a title\nCompleted (0)\n"
        )

    def test_show_names_its_bucket(self, started: Outcome, tmp_path: Path) -> None:
        assert "  bucket       in-progress\n" in fgraph(["show", "S-0001"], tmp_path).out


class TestATaskOfAStartedStoryStarted:
    @pytest.fixture
    def started(self, tmp_path: Path) -> Outcome:
        return runs(tmp_path, ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"])

    def test_start_names_the_task_and_its_story(self, started: Outcome) -> None:
        assert started.out == "started T-0001 of S-0001\n"

    def test_show_lists_the_task_in_progress(self, started: Outcome, tmp_path: Path) -> None:
        assert fgraph(["show", "S-0001"], tmp_path).out.endswith(
            "Tasks (1)\n"
            "  T-0001  a task title\n"
            "    bucket           in-progress\n"
            "    expected output  an output\n"
        )


@pytest.mark.parametrize(
    ("argvs", "error"),
    [
        ([ADD_STORY, ["start", "S-0001"]], "S-0001 has no Task to start with"),
        ([ADD_STORY, ADD_TASK, ["start", "T-0001"]], "T-0001 cannot start: S-0001 is in Backlog"),
        (
            [ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "S-0001"]],
            "S-0001 is started already",
        ),
        (
            [ADD_STORY, ADD_TASK, ["start", "S-0001"], ["start", "T-0001"], ["start", "T-0001"]],
            "T-0001 is started already",
        ),
        ([["start", "S-0002"]], "no Story S-0002 in the record"),
        ([ADD_STORY, ADD_TASK, ["start", "T-0002"]], "no Task T-0002 in the record"),
        (
            [["start", "X-0001"]],
            "'X-0001' is no Story, Upkeep, Bug, Spike, Risk, Task or Feature id",
        ),
    ],
    ids=[
        "story-without-task",
        "task-of-story-in-backlog",
        "story-started-twice",
        "task-started-twice",
        "unknown-story",
        "unknown-task",
        "no-id",
    ],
)
def test_a_start_refused_exits_with_two_and_names_why(
    argvs: list[list[str]], error: str, tmp_path: Path
) -> None:
    outcome = runs(tmp_path, *argvs)
    assert (outcome.status, outcome.err.splitlines()[-1]) == (2, f"fgraph: error: {error}")
