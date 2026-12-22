"""The six kinds of item are written once, as the members of WorkKind, read from the source.

A module holds a kind as a quoted word only where a file or a command line needs the word of its
key: a quoted kind in a tuple, a set, a list, a comparison, a pattern of a match or a call is
the Enum written out again, and fails here naming the line.
"""

import ast
from pathlib import Path

import pytest

from flowgraph.work_kind import HELD, WORK_ITEMS, WorkKind

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

PACKAGE = Path(__file__).parents[1] / "src" / "flowgraph"

# The words of a kind: the one place a test writes them out is the Enum itself.
WORDS = frozenset(kind.value for kind in WorkKind)

# Modules that hold a kind word without writing the Enum out again: the Enum itself, the names of
# the terms of the process, which are not kinds of item, and the tools of fgraph mcp, whose
# arguments U-0149 owns, and the words of the command line a seeded record runs, a module at the
# 250 lines the source allows.
OTHER = frozenset({"work_kind.py", "term/process.py", "mcp/adds.py", "command/seed.py"})


def written(source: str, words: frozenset[str] = WORDS) -> list[int]:
    """The lines of the source that write one of the words, the kinds by default, as a quoted word.

    A docstring, the key of a dict (the name of a field a document prints), the one word of a
    Literal and the names an `__all__` exports are not read.
    """
    tree = ast.parse(source)
    skipped: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            skipped |= {id(key) for key in node.keys if key is not None}
        if isinstance(node, ast.Subscript) and ast.unparse(node.value) == "Literal":
            skipped.add(id(node.slice))
        if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "__all__":
            skipped |= {id(each) for each in ast.walk(node.value)}
        documented = isinstance(
            node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
        )
        if documented and node.body and isinstance(node.body[0], ast.Expr):
            skipped.add(id(node.body[0].value))
    return sorted(
        {
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and node.value in words and id(node) not in skipped
        }
    )


def in_modules(*names: str) -> dict[str, list[int]]:
    """The lines that write a kind in each of the modules under src/flowgraph, by module."""
    found = {name: written((PACKAGE / name).read_text(encoding="utf-8")) for name in names}
    return {name: lines for name, lines in found.items() if lines}


def test_work_kind_holds_the_six_words_in_the_order_of_the_configuration() -> None:
    assert list(WorkKind) == ["feature", "story", "bug", "spike", "upkeep", "risk"]


def test_the_work_items_are_the_members_of_work_kind_but_the_feature_and_the_risk() -> None:
    assert set(WorkKind) - {WorkKind.FEATURE, WorkKind.RISK} == WORK_ITEMS
    assert WORK_ITEMS | {WorkKind.RISK} == HELD


def test_a_quoted_kind_is_found_in_a_comparison_a_tuple_and_a_pattern() -> None:
    source = "a = x == 'story'\nb = ('bug', 'risk')\nmatch x:\n    case 'spike':\n        pass\n"
    assert written(source) == [1, 2, 4]


def test_a_member_a_docstring_and_the_key_of_a_dict_are_no_quoted_kind() -> None:
    source = (
        '"""A story."""\nkind = WorkKind.STORY\nfields = {"feature": 1}\nsay = "story of a bug"\n'
    )
    assert written(source) == []


def test_graph_shortfall_and_record_write_no_kind() -> None:
    assert (
        in_modules(
            "graph/read.py",
            "graph/view.py",
            "shortfall/items.py",
            "record/config_key.py",
            "record/tracker.py",
        )
        == {}
    )


def test_tracker_writes_no_kind() -> None:
    assert (
        in_modules(
            "tracker/__init__.py",
            "tracker/description.py",
            "tracker/new_lines.py",
            "tracker/plan.py",
            "tracker/pull_moves.py",
            "tracker/push.py",
            "tracker/said.py",
            "tracker/step.py",
        )
        == {}
    )


def test_parser_writes_no_kind() -> None:
    assert (
        in_modules(
            "parser/add.py",
            "parser/added.py",
            "parser/command.py",
            "parser/said.py",
            "parser/stated.py",
            "parser/untagged.py",
        )
        == {}
    )


def test_about_and_status_write_no_kind() -> None:
    assert (
        in_modules(
            "about/document.py",
            "status/document.py",
            "status/show_document.py",
        )
        == {}
    )


def test_no_module_of_the_source_writes_a_kind() -> None:
    names = sorted(
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if path.relative_to(PACKAGE).as_posix() not in OTHER
    )
    assert in_modules(*names) == {}
