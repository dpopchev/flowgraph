"""The words of the states and of the buckets are the members of StateName and Bucket.

A module holds a state or a bucket as a quoted word only where a file, a table of the
configuration or a command line needs the word of its key: a quoted state in a constant, a
tuple, a set, a comparison or a call is the Enum written out again, and fails here naming the line.
"""

import pytest

from flowgraph.record.listing import Bucket
from flowgraph.task import StateName
from tests.test_kinds_written_once import PACKAGE, written

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

# The words of the states and of the buckets: the one place a test writes them out is the Enums.
WORDS = frozenset(member.value for member in [*StateName, *Bucket])

# The Enums themselves, and the names of the terms of the process, which are no state.
OTHER = frozenset({"task/model.py", "record/listing.py", "term/process.py"})

# A word a module holds that is no state nor bucket: the name of a field or of a table a file
# holds, the member of another Enum, a status the pull request of Azure DevOps answers with.
FIELDS = {
    "about/changed.py": {"removed"},
    "record/config_file.py": {"blocked"},
    "record/limits.py": {"started"},
    "tracker/asked_text.py": {"blocked"},
    "tracker/azure_pull.py": {"completed"},
    "tracker/drift.py": {"blocked"},
    "tracker/pull_moves.py": {"blocked"},
}


def in_modules(*names: str) -> dict[str, list[int]]:
    """The lines that write a state or a bucket in each of the modules under src/flowgraph."""
    found = {
        name: written((PACKAGE / name).read_text(encoding="utf-8"), WORDS - FIELDS.get(name, set()))
        for name in names
    }
    return {name: lines for name, lines in found.items() if lines}


def test_the_words_are_the_five_states_and_the_four_buckets() -> None:
    assert sorted(WORDS) == [
        "backlog",
        "blocked",
        "completed",
        "in-progress",
        "removed",
        "started",
    ]
    assert list(Bucket) == ["backlog", "in-progress", "completed", "removed"]


def test_a_bucket_is_a_str_where_the_record_writes_it_and_a_tuple_of_them_is_the_keys() -> None:
    assert f"tracker.state-{Bucket.IN_PROGRESS}" == "tracker.state-in-progress"
    assert Bucket.COMPLETED == "completed"
    assert StateName.COMPLETED == "completed"


def test_a_quoted_state_is_found_in_a_constant_a_tuple_and_a_comparison() -> None:
    source = "A = 'blocked'\nB = ('completed', 'removed')\nc = x.state == 'started'\n"
    assert written(source, WORDS) == [1, 2, 3]


def test_a_member_a_docstring_a_dict_key_and_a_one_word_literal_are_no_quoted_state() -> None:
    source = (
        '"""A started item."""\nkind = StateName.STARTED\nfields = {"started": 1}\n'
        'state: Literal["backlog"]\nsay = "started a task"\n'
    )
    assert written(source, WORDS) == []
    assert written('state: Literal["backlog", "started"]\n', WORDS) == [1]


def test_the_record_writes_no_state_nor_bucket() -> None:
    assert in_modules("record/config_key.py", "record/tracker.py") == {}


def test_across_graph_item_tracker_and_development_write_no_state_nor_bucket() -> None:
    assert (
        in_modules(
            "across/done_item.py",
            "graph/view.py",
            "item/risk_complete.py",
            "tracker/__init__.py",
            "tracker/new_lines.py",
            "development/release_since.py",
        )
        == {}
    )


def test_no_module_of_the_source_writes_a_state_or_a_bucket() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if path.relative_to(PACKAGE).as_posix() not in OTHER
    )
    assert in_modules(*names) == {}


def test_status_writes_no_state_nor_bucket() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in (PACKAGE / "status").rglob("*.py")
        if path.relative_to(PACKAGE).as_posix() not in OTHER
    )
    assert in_modules(*names) == {}


def test_feature_work_item_and_the_frame_write_no_state_nor_bucket() -> None:
    assert (
        in_modules(
            "feature/views.py",
            "feature/realizes.py",
            "work_item/overlap.py",
            "status/frame.py",
        )
        == {}
    )
