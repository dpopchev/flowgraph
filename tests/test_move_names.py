"""Every move of flowgraph is named for the state it returns, every command over one with an active
verb and its object (U-0142#6), read from the source.

A move is a participle with the noun of what it returns, a move of a Task inside its work item is
with, the participle and the Task, a command an active verb with the term it changes, with item
where it takes a work item or a Task and any_item where it takes the id of any kind; a check that
returns no state reads as a question. The names are read from the defs of each module, so an
import of a name a module does not define counts for none.
"""

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge  # each test reads the files of the package on the disk

ROOT = Path(__file__).parents[1]
PACKAGE = ROOT / "src" / "flowgraph"


def defined(module: str) -> set[str]:
    """The names of the functions defined at the top level of the module under src/flowgraph."""
    tree = ast.parse((PACKAGE / f"{module}.py").read_text(encoding="utf-8"))
    return {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}


def test_a_move_of_a_task_inside_its_work_item_is_with_its_participle_and_the_task() -> None:
    moves = {"started", "blocked", "amended", "unblocked", "removed", "completed"}
    names = defined("work_item/tasks")
    assert {f"with_{move}_task" for move in moves} <= names
    assert not {f"{move}_task" for move in moves} & names
