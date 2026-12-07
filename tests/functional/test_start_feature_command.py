"""The criterion of S-0079: the refusal of a start under a Feature not started names its way out.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened.
"""

from pathlib import Path

import pytest

from tests.functional.command import runs

pytestmark = pytest.mark.functional

ADD_FEATURE = ["add", "feature", "a feature title", "--criterion", "a criterion"]
ADD_STORY = [
    "add",
    "story",
    "a title",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
    "--parent",
    "F-0001",
]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
RECORD = (ADD_FEATURE, ADD_STORY, ADD_TASK)
START_STORY = ["start", "S-0001"]
START_FEATURE = ["start", "F-0001"]


def test_the_start_of_a_story_under_a_feature_not_started_names_the_command_that_starts_it(
    tmp_path: Path,
) -> None:
    """The refusal of the start names fgraph start F-0001 as the way past it."""
    outcome = runs(tmp_path, *RECORD, START_STORY)
    last_line = (
        "fgraph: error: S-0001 cannot start: F-0001 is not started: fgraph start F-0001 starts it"
    )
    assert (outcome.status, outcome.err.splitlines()[-1:]) == (2, [last_line])


def test_the_command_the_refusal_names_starts_the_feature(tmp_path: Path) -> None:
    """The command the refusal names starts the Feature, then the Story starts under it."""
    outcome = runs(tmp_path, *RECORD, START_STORY, START_FEATURE)
    assert (outcome.status, outcome.out) == (0, "started F-0001 with S-0001\n")
