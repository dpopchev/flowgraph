"""The criterion of B-0021: fgraph graph prints each Task node with its state.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "a title", *CRITERION]
ADD_TASKS = [
    ["add", "task", f"task {number}", "--parent", "S-0001", "--output", "an output"]
    for number in range(4)
]
BLOCK = ["block", "T-0002", "--reason", "the review is not back", "--waiting-on", "the reviewer"]
# T-0001 stays in Backlog, T-0002 is blocked, T-0003 started, T-0004 completed.
MOVES = [
    ["start", "S-0001"],
    ["start", "T-0002"],
    BLOCK,
    ["start", "T-0004"],
    ["complete", "T-0004", "--commit", "abc1234"],
    ["start", "T-0003"],
]


class TestAStoryHoldingATaskInBacklogABlockedOneAStartedOneAndACompletedOne:
    @pytest.fixture
    def graph(self, tmp_path: Path) -> Outcome:
        for argv in (ADD_STORY, *ADD_TASKS, *MOVES):
            fgraph(argv, tmp_path)
        return fgraph(["graph"], tmp_path)

    def nodes(self, graph: Outcome) -> dict[str, dict[str, str | None]]:
        return {node["id"]: node for node in json.loads(graph.out)["nodes"]}

    def state_of(self, graph: Outcome, task: str) -> tuple[str | None, str | None]:
        node = self.nodes(graph)[task]
        return node["bucket"], node.get("state")

    def test_graph_exits_with_zero(self, graph: Outcome) -> None:
        assert graph.status == 0

    def test_the_task_in_backlog_is_in_backlog(self, graph: Outcome) -> None:
        assert self.state_of(graph, "T-0001") == ("backlog", "backlog")

    def test_the_blocked_task_is_in_progress_as_blocked(self, graph: Outcome) -> None:
        assert self.state_of(graph, "T-0002") == ("in-progress", "blocked")

    def test_the_started_task_is_in_progress_as_started(self, graph: Outcome) -> None:
        assert self.state_of(graph, "T-0003") == ("in-progress", "started")

    def test_the_completed_task_is_completed(self, graph: Outcome) -> None:
        assert self.state_of(graph, "T-0004") == ("completed", "completed")
