"""The words of the tracker are the members of two Enums, DriftField and Move, read from the source.

A module of the tracker holds a field of a drift or a move as a quoted word only where a file or a
protocol needs the word of its key: a quoted field in a constant, a tuple, a comparison or a
call is the Enum written out again, and fails here naming the line.
"""

import pytest

from flowgraph.tracker.drift_field import DriftField
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

FIELDS = frozenset(field.value for field in DriftField)

# A word a module holds that is no field of a drift: the key of the node of the graph, the word
# the pull prints for what it did to a blocked item.
OTHER_FIELDS = {"tracker/__init__.py": {"title"}, "tracker/pull_moves.py": {"blocked"}}

# The tracker modules, and the command that runs the pull.
TRACKER = (
    "command/tracker_pull.py",
    *(path.relative_to(PACKAGE).as_posix() for path in (PACKAGE / "tracker").glob("*.py")),
)


def in_modules(
    words: frozenset[str], other: dict[str, set[str]], *names: str
) -> dict[str, list[int]]:
    """The lines that write one of the words in each of the modules under src/flowgraph."""
    found = {
        name: written((PACKAGE / name).read_text(encoding="utf-8"), words - other.get(name, set()))
        for name in names
    }
    return {name: lines for name, lines in found.items() if lines}


def test_a_drift_field_holds_the_four_words_in_the_order_the_blocks_of_an_item_print() -> None:
    assert list(DriftField) == ["title", "description", "state", "blocked"]


def test_a_drift_field_is_the_str_a_drift_line_and_the_file_of_the_last_push_write() -> None:
    assert f"{DriftField.STATE}\t{DriftField.BLOCKED}" == "state\tblocked"
    assert {DriftField.TITLE: "a"} == {"title": "a"}


def test_a_quoted_field_is_found_in_a_tuple_a_comparison_and_a_call() -> None:
    source = "A = ('title', 'state')\nb = x.field == 'blocked'\nc = last.get('description')\n"
    assert written(source, FIELDS) == [1, 2, 3]


def test_a_member_a_docstring_a_dict_key_and_a_one_word_literal_are_no_quoted_field() -> None:
    source = (
        '"""A title."""\nfield = DriftField.STATE\nfile = {"title": 1}\n'
        'bucket: Literal["state"]\nsay = "title of a story"\n'
    )
    assert written(source, FIELDS) == []


def test_the_tracker_writes_no_field_of_a_drift() -> None:
    assert (
        in_modules(FIELDS, OTHER_FIELDS, *(n for n in TRACKER if n != "tracker/drift_field.py"))
        == {}
    )
