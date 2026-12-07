"""The expected of the Bug B-0055: fgraph brief names a governed path by fgraph complete's rule.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so a --governs path is kept as given.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import runs

pytestmark = pytest.mark.functional

STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
DECISION = "the gate holds no state"
FIRST = ["note", "S-0001", "--decision", DECISION, "--governs", "src/gate.py"]
BRIEF_JSON = ["brief", "S-0001", "--format", "json"]


def governed_texts(cwd: Path) -> list[str]:
    """The text of each line the JSON brief of S-0001 lists under governed_by."""
    document = json.loads(runs(cwd, BRIEF_JSON).out)
    return [line["text"] for line in document["governed_by"]]


def task_argv(title: str, output: str) -> list[str]:
    """The command that files a Task of S-0001 with the given title and expected output."""
    return ["add", "task", title, "--parent", "S-0001", "--output", output]


def governed_by_task(tmp_path: Path, title: str, output: str) -> list[str]:
    """The governed lines of S-0001 once a Task with this title and output is filed beside it."""
    runs(tmp_path, STORY, FIRST, task_argv(title, output))
    return governed_texts(tmp_path)


def test_a_task_whose_output_names_the_governed_path_governs_it(tmp_path: Path) -> None:
    assert governed_by_task(tmp_path, "a task title", "changed: src/gate.py holds the gate") == [
        DECISION
    ]


def test_a_task_whose_title_names_the_governed_path_governs_it(tmp_path: Path) -> None:
    title = "Hold src/gate.py -> the gate holds no state"
    assert governed_by_task(tmp_path, title, "changed: the gate holds no state") == [DECISION]


def test_a_task_whose_output_names_the_path_with_a_leading_dot_slash_governs_it(
    tmp_path: Path,
) -> None:
    assert governed_by_task(tmp_path, "a task title", "changed: ./src/gate.py holds the gate") == [
        DECISION
    ]


def test_a_task_whose_output_joins_the_path_after_an_equals_sign_does_not_govern_it(
    tmp_path: Path,
) -> None:
    assert (
        governed_by_task(tmp_path, "a task title", "changed: --file=src/gate.py holds the gate")
        == []
    )
