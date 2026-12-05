"""Which knowledge lines govern a path a Task of a work item names, as a whole path."""

from datetime import UTC, datetime

import pytest

from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.brief.model import governing
from flowgraph.task.model import TaskRow

pytestmark = pytest.mark.view

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def line(item: str, *governs: str) -> KnowledgeEntry:
    return KnowledgeEntry(item, "decision", NOW, "a text", governs=list(governs))


def task(expected_output: str, description: str = "") -> TaskRow:
    return TaskRow("T-0001", "a title", expected_output, description, "backlog")


def titled(title: str, expected_output: str) -> TaskRow:
    return TaskRow("T-0001", title, expected_output, "", "backlog")


def kept(entries: list[KnowledgeEntry], tasks: list[TaskRow]) -> list[str]:
    return [entry.item for entry in governing(entries, tasks)]


def kept_for_output(expected_output: str) -> list[str]:
    return kept([line("S-0001", "src/gate.py")], [task(expected_output)])


def test_a_line_governs_when_the_expected_output_of_a_task_names_its_path() -> None:
    assert kept([line("S-0001", "src/gate.py")], [task("changed: src/gate.py holds")]) == ["S-0001"]


def test_a_line_governs_when_the_description_of_a_task_names_its_path() -> None:
    assert kept([line("S-0001", "src/gate.py")], [task("an output", "edit src/gate.py.")]) == [
        "S-0001"
    ]


def test_a_path_inside_a_longer_path_is_not_named() -> None:
    assert kept([line("S-0001", "src/gate.py")], [task("changed: tests/src/gate.py")]) == []


def test_a_path_with_a_longer_name_is_not_named() -> None:
    assert kept([line("S-0001", "src/gate.py")], [task("changed: src/gate.pyi")]) == []


def test_a_line_that_governs_nothing_a_task_names_is_left_out() -> None:
    assert kept([line("S-0001", "src/other.py"), line("S-0002")], [task("src/gate.py")]) == []


def test_a_line_with_one_path_named_among_several_governs() -> None:
    entries = [line("S-0001", "src/other.py", "src/gate.py")]
    assert kept(entries, [task("changed: src/gate.py")]) == ["S-0001"]


def test_the_lines_keep_the_order_they_were_given_in() -> None:
    entries = [line("S-0002", "src/gate.py"), line("S-0001", "src/gate.py")]
    assert kept(entries, [task("changed: src/gate.py")]) == ["S-0002", "S-0001"]


def test_a_line_governs_when_the_title_of_a_task_names_its_path() -> None:
    assert kept([line("S-0001", "src/gate.py")], [titled("Hold src/gate.py", "an output")]) == [
        "S-0001"
    ]


def test_a_line_governs_when_the_output_names_its_directory_with_a_trailing_slash() -> None:
    entries = [line("S-0001", "src/flowgraph/gate.py")]
    assert kept(entries, [task("changed: src/flowgraph/ holds the gate")]) == ["S-0001"]


def test_a_line_governs_when_the_output_names_its_path_with_a_leading_dot_slash() -> None:
    assert kept_for_output("changed: ./src/gate.py holds the gate") == ["S-0001"]


def test_a_line_does_not_govern_a_path_joined_to_an_equals_sign() -> None:
    assert kept_for_output("changed: --file=src/gate.py holds the gate") == []


def test_a_line_does_not_govern_a_path_with_a_suffix() -> None:
    assert kept_for_output("changed: src/gate.py.bak holds the gate") == []


def test_a_line_does_not_govern_a_path_with_a_possessive() -> None:
    assert kept_for_output("changed: src/gate.py's gate") == []


def test_a_line_does_not_govern_a_path_joined_to_another_by_a_pipe() -> None:
    assert kept_for_output("changed: src/gate.py|src/other.py") == []


def test_a_line_does_not_govern_a_path_joined_to_another_by_a_comma() -> None:
    assert kept_for_output("changed: src/gate.py,src/other.py") == []


def test_a_line_does_not_govern_a_path_in_bold_markup() -> None:
    assert kept_for_output("changed: **src/gate.py** holds the gate") == []


def test_a_line_does_not_govern_a_path_in_link_markup() -> None:
    assert kept_for_output("changed: [src/gate.py](x) holds the gate") == []


def test_a_line_does_not_govern_a_path_after_a_colon_of_a_word() -> None:
    assert kept_for_output("changed: a:src/gate.py holds the gate") == []


def test_a_line_does_not_govern_a_path_followed_by_a_colon_and_a_word() -> None:
    assert kept_for_output("changed: src/gate.py:test holds the gate") == []


# Guards: a line number or a test name after the path is cut, so these pass on their first run.
def test_a_line_governs_when_the_output_names_its_path_with_a_line_number() -> None:
    assert kept_for_output("changed: src/gate.py:12 holds the gate") == ["S-0001"]


def test_a_line_governs_when_the_output_names_its_path_with_a_test_name() -> None:
    assert kept_for_output("changed: src/gate.py::test_x holds the gate") == ["S-0001"]


def test_a_line_governs_when_the_output_names_a_path_under_its_folder() -> None:
    entries = [line("S-0001", "src/pkg")]
    assert kept(entries, [task("changed: src/pkg/module.py holds the gate")]) == ["S-0001"]


def test_a_line_governs_a_folder_given_with_a_trailing_slash() -> None:
    entries = [line("S-0001", "src/pkg/")]
    assert kept(entries, [task("changed: src/pkg/module.py holds the gate")]) == ["S-0001"]


def test_a_line_does_not_govern_a_folder_whose_letters_only_start_the_path() -> None:
    entries = [line("S-0001", "src/pkg")]
    assert kept(entries, [task("changed: src/pkgx/module.py holds the gate")]) == []


def test_a_line_does_not_govern_a_folder_a_path_after_out_of_bounds_lies_under() -> None:
    entries = [line("S-0001", "src/pkg")]
    assert kept(entries, [task("changed: src/a.py", "Out of bounds: src/pkg/module.py")]) == []
