"""Which of the paths given a Task names, as a whole path, by the rule of governing."""

import pytest

from flowgraph.brief.model import named_paths
from flowgraph.task.model import TaskRow

pytestmark = pytest.mark.view


def task(expected_output: str, description: str = "") -> TaskRow:
    return TaskRow("T-0001", "a title", expected_output, description, "backlog")


def test_a_path_named_in_the_expected_output_is_given() -> None:
    assert named_paths(["src/gate.py"], [task("changed: src/gate.py holds")]) == ["src/gate.py"]


def test_a_path_named_in_the_description_is_given() -> None:
    assert named_paths(["src/gate.py"], [task("an output", "edit src/gate.py.")]) == ["src/gate.py"]


def test_a_path_with_a_longer_name_is_not_named() -> None:
    assert named_paths(["src/gate.py"], [task("changed: src/gate.pyc")]) == []


def test_a_path_inside_a_longer_path_is_not_named() -> None:
    assert named_paths(["src/gate.py"], [task("changed: lib/src/gate.py")]) == []


def test_two_paths_named_come_in_the_order_given() -> None:
    tasks = [task("changed: src/lane.py and src/gate.py")]
    assert named_paths(["src/gate.py", "src/lane.py"], tasks) == ["src/gate.py", "src/lane.py"]


def test_a_folder_with_a_path_under_it_named_is_given() -> None:
    assert named_paths(["src/pkg"], [task("changed: src/pkg/module.py holds")]) == ["src/pkg"]


def test_a_folder_whose_letters_only_start_a_named_path_is_not_given() -> None:
    assert named_paths(["src/pkg"], [task("changed: src/pkgx/module.py holds")]) == []
