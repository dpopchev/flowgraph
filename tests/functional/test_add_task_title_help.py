"""The help of fgraph add task states the title of a Task as a rule, its result once in --output."""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


@pytest.mark.xfail(strict=True)
def test_the_help_of_the_title_of_a_task_states_the_rule(tmp_path: Path) -> None:
    outcome = fgraph(["add", "task", "--help"], tmp_path)
    help_text = " ".join(outcome.out.split())
    rule = "an action verb and its work object, with no arrow or target state"
    assert (outcome.status, rule in help_text) == (0, True)


@pytest.mark.xfail(strict=True)
def test_the_help_of_output_says_the_result_is_written_once_here(tmp_path: Path) -> None:
    outcome = fgraph(["add", "task", "--help"], tmp_path)
    help_text = " ".join(outcome.out.split())
    written = "the result of the Task, written once here"
    assert (outcome.status, written in help_text) == (0, True)
