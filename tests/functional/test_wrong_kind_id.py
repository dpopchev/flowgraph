"""The criterion of a work item command given the id of a Feature: it names every kind it takes.

`fgraph add task --parent` takes a Story, an Upkeep, a Bug and a Spike; `fgraph reorder`,
`fgraph amend` and `fgraph remove` take a Feature too (tests/functional/test_reorder_feature.py,
tests/functional/test_amend_feature.py, tests/functional/test_remove_feature.py). Run end to end
on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph, runs

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = ["add", "story", "a title", *CRITERION]
REFUSAL = "fgraph: error: 'F-0001' is no Story, Upkeep, Bug, Spike or Risk id"


@pytest.mark.parametrize(
    "argv",
    [["add", "task", "a task title", "--parent", "F-0001", "--output", "an output"]],
    ids=["add-task-parent"],
)
def test_a_work_item_command_given_a_feature_id_exits_with_two_and_names_every_kind_it_takes(
    argv: list[str], tmp_path: Path
) -> None:
    outcome = runs(tmp_path, ADD_FEATURE, ADD_STORY, argv)
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [REFUSAL])


@pytest.mark.parametrize(
    ("argv", "kinds"),
    [
        (["start", "X-1"], "Story, Upkeep, Bug, Spike, Risk, Task or Feature"),
        (["complete", "X-1"], "Story, Upkeep, Bug, Spike, Risk, Task or Feature"),
        (["amend", "X-1", "--title", "a title"], "Story, Upkeep, Bug, Spike, Risk or Feature"),
        (
            ["amend", "X-1", "--criterion", "a criterion"],
            "Story, Upkeep, Bug, Spike, Risk or Feature",
        ),
        (
            ["remove", "X-1", "--reason", "a reason"],
            "Story, Upkeep, Bug, Spike, Risk, Task or Feature",
        ),
    ],
    ids=["start", "complete", "amend", "amend-criteria", "remove"],
)
def test_a_command_that_takes_a_feature_given_no_id_exits_with_two_and_names_the_feature_too(
    argv: list[str], kinds: str, tmp_path: Path
) -> None:
    outcome = fgraph(argv, tmp_path)
    named = f"fgraph: error: 'X-1' is no {kinds} id"
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [named])
