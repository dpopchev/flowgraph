"""Every move of flowgraph is named for the state it returns, every command over one with an active
verb and its object (U-0142#6), read from the source.

A move is a participle with the noun of what it returns, a move of a Task inside its work item is
with, the participle and the Task, a command an active verb with the term it changes, with item
where it takes a work item or a Task and any_item where it takes the id of any kind; a check that
returns no state reads as a question. The names are read from the defs of each module, so an
import of a name a module does not define counts for none.
"""

import ast
import tokenize
from pathlib import Path

import pytest

from flowgraph.about.domains_callers import reading_of, with_commands
from flowgraph.about.domains_moves import actions_of
from flowgraph.about.domains_role import listing_of
from flowgraph.about.domains_world import states_of, world_of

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


def test_a_move_of_a_task_is_a_participle_with_the_task() -> None:
    moves = {"started", "blocked", "unblocked", "removed", "completed"}
    assert {f"{move}_task" for move in moves} <= defined("task/moves")
    assert not moves & defined("task/moves")
    assert "amended_task" in defined("task/amend")
    assert "amended" not in defined("task/amend")
    assert "completed_tasks" in defined("task/list")
    assert "all_completed" not in defined("task/list")


def test_a_move_of_a_work_item_and_of_a_criterion_holds_its_noun() -> None:
    handed = defined("work_item/handed")
    assert {"handed_work_item", "handed_started_work_item"} <= handed
    assert "handed_over" not in handed
    assert "open_work_item" in defined("work_item/moves")
    assert "still_open" not in defined("work_item/moves")
    assert "answered_hazard" in defined("criterion/hazard")
    assert "make_answered_hazard" not in defined("criterion/hazard")
    assert "settled_criterion" in defined("criterion/settle")
    assert "settled" not in defined("criterion/settle")
    assert "settled_criterion_as_held" in defined("work_item/held_settle")
    assert "settled_as_held" not in defined("work_item/held_settle")


def public_defs() -> list[str]:
    """The name of each public def, class or assigned name at the top level of a module of
    src/flowgraph, once per module that defines it."""
    found: list[str] = []
    for path in sorted(PACKAGE.rglob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                found.append(node.name)
            elif isinstance(node, ast.Assign):
                found += [target.id for target in node.targets if isinstance(target, ast.Name)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                found.append(node.target.id)
    return [name for name in found if not name.startswith("_")]


# The names U-0142 writes, and those it keeps for a work item or a Task.
WRITTEN = (
    *(f"with_{move}_task" for move in ("started", "blocked", "amended", "unblocked")),
    *(f"with_{move}_task" for move in ("removed", "completed")),
    *(f"{move}_task" for move in ("started", "blocked", "unblocked", "removed", "completed")),
    "amended_task",
    "completed_tasks",
    "handed_work_item",
    "handed_started_work_item",
    "open_work_item",
    "answered_hazard",
    "settled_criterion",
    "settled_criterion_as_held",
    "start_feature",
    "complete_feature",
    "block_any_item",
    "unblock_any_item",
    "remove_any_item",
    "amend_any_item",
    "note_any_item",
    "react",
    "feature_is_completed",
    "block_item",
    "unblock_item",
    "remove_item",
)


def test_a_command_is_an_active_verb_with_its_object_and_a_check_a_question() -> None:
    assert "start_feature" in defined("command/start")
    assert "complete_feature" in defined("across/feature_item")
    assert {"block_any_item", "unblock_any_item"} <= defined("command/block")
    assert "remove_any_item" in defined("command/remove")
    assert "amend_any_item" in defined("command/amend")
    assert "note_any_item" in defined("command/note")
    assert "react" in defined("command/react")
    assert "feature_is_completed" in defined("command/land_checks")
    assert {"block_item", "unblock_item"} <= defined("item/moves")
    assert "remove_item" in defined("item/commands")
    gone = {
        "start_feature_item",
        "complete_feature_item",
        "block_named",
        "unblock_named",
        "remove_named",
        "amend_named",
        "note_named",
        "reacted",
    }
    assert not gone & set(public_defs())


def test_no_name_this_item_writes_is_defined_twice_in_the_source_folder() -> None:
    names = public_defs()
    assert {name: names.count(name) for name in WRITTEN} == dict.fromkeys(WRITTEN, 1)


def test_the_four_listings_name_each_move_with_its_noun_and_each_command_with_its_object() -> None:
    texts = {
        path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
        for path in (ROOT / "src").rglob("*.py")
    }
    vocabulary = sorted(path.stem for path in (ROOT / ".fgraph" / "terms").glob("*.toml"))
    states = states_of(world_of(vocabulary, texts))
    reading = reading_of(texts)
    moves: list[str] = []
    commands: set[str] = set()
    for term in ("feature", "task", "work-item", "invariant"):
        domains = listing_of(term, texts).domains
        held = {domain.path: actions_of(domain, texts) for domain in domains}
        found = with_commands(held, reading, texts, states)
        for actions in found.values():
            for move in actions.moves if actions else ():
                moves.append(move.name)
                commands.update(command.name for command in move.run_by)
    nouns = ("_task", "_tasks", "_work_item", "_feature", "_hazard")
    assert [move for move in moves if not move.endswith(nouns)] == []
    assert {"start_feature", "complete_feature", "block_any_item", "react"} <= commands
    assert not {"reacted", "block_named", "start_feature_item", "remove_named"} & commands


def _test_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}


def test_the_page_the_docstrings_and_the_tests_name_no_function_by_its_old_name() -> None:
    page = (ROOT / "docs" / "domain-model.md").read_text(encoding="utf-8")
    old = ("reacted", "block_named", "unblock_named", "remove_named", "start_feature_item")
    assert [name for name in old if f"`{name}`" in page] == []
    assert "refused by `settled_criterion`" in page
    with (PACKAGE / "about" / "domains_moves.py").open(encoding="utf-8") as module:
        first = next(tokenize.generate_tokens(module.readline)).string
    assert "change the state" not in first
    tests = ROOT / "tests"
    names = (
        _test_names(tests / "about" / "test_domains_text.py")
        | _test_names(tests / "about" / "test_domains_moves_text.py")
        | _test_names(tests / "functional" / "test_about_domains.py")
    )
    assert [name for name in names if "changes_state" in name or "change_of_state" in name] == []
