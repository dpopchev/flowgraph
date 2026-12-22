"""The small closed sets of the source are each one Enum, read from the source: the parts of a Task,
the kinds of edge of the graph and the answer of a Risk in its held file.

A module holds a word of such a set as a quoted word only where a file or a printed document
needs the word of its key: a quoted word in a tuple, a constant, a comparison or a call is the Enum
written out again, and fails here naming the line. Words as title, output, check, about and
names are common ones, so each set is read in the modules where it lives, never in the whole
source.
"""

import pytest

from flowgraph.item.amend import TASK_PARTS
from flowgraph.task import TaskPart
from flowgraph.work_item.amend import TASK_PARTS as TASK_ONLY_PARTS
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

PART_WORDS = frozenset(part.value for part in TaskPart)


def in_modules(words: frozenset[str], *names: str) -> dict[str, list[int]]:
    """The lines that write one of the words in each of the modules under src/flowgraph."""
    found = {name: written((PACKAGE / name).read_text(encoding="utf-8"), words) for name in names}
    return {name: lines for name, lines in found.items() if lines}


def test_task_part_holds_title_description_output_check_and_guard_in_that_order() -> None:
    assert list(TaskPart) == ["title", "description", "output", "check", "guard"]


def test_the_parts_an_amend_takes_are_built_from_the_members_of_task_part() -> None:
    assert tuple(TaskPart) == TASK_PARTS
    assert TASK_ONLY_PARTS == (TaskPart.OUTPUT, TaskPart.CHECK, TaskPart.GUARD)


def test_the_amends_of_a_task_write_no_part_of_a_task() -> None:
    assert in_modules(PART_WORDS, "item/amend.py") == {}
    # a work item keeps its title: said("title", ...) names the part of the work item.
    assert in_modules(PART_WORDS - {"title"}, "work_item/amend.py") == {}
