"""The option --rule of add story: exactly one of --then and --rule, and two rules or more."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store
from flowgraph.criterion import Rules
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added
from flowgraph.store.queue import make_queue
from flowgraph.story import StoryState, story_row
from flowgraph.work_item import work_item_detail
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.edge

CWD = Path("/work")
BASE = ["add", "story", "a title", "--given", "a state", "--when", "an action"]
TWO = ["--rule", "one rule", "--rule", "another rule"]


def parsed(argv: list[str]) -> argparse.Namespace:
    """The arguments of the command line, parsed."""
    return build_command_line().parser.parse_args(argv)


def never_read(*_: object) -> Never:
    """The read of one Story, which an add never asks for."""
    raise AssertionError("no Story is read one by one here")


def added(argv: Sequence[str]) -> Outcome:
    """Run the command in CWD on a record with no items."""
    saved: list[StoryState] = []
    return fgraph(
        argv,
        CWD,
        record=False,
        is_dir=lambda path: path == CWD / ".fgraph",
        open_store=lambda _: Store(
            find_work_item_rows=lambda kind: [
                story_row(story) for story in saved if story.id.kind == kind
            ],
            load_work_item=never_read,
            find_work_item_detail=lambda item_id: work_item_detail(
                next(story for story in saved if story.id == item_id)
            ),
            find_task_ids=lambda: [],
            save_work_item=saved.append,
            load_queue=lambda: make_queue([]),
            save_queue=lambda _: None,
            find_changed_files=lambda: [],
            restore_files=lambda: None,
        ),
    )


def refused(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[object, str]:
    """The exit status of the parse of the command line and the last line it wrote to stderr."""
    with pytest.raises(SystemExit) as stopped:
        parsed(argv)
    return stopped.value.code, capsys.readouterr().err.splitlines()[-1]


def test_two_rules_state_the_then_of_the_story_in_rules() -> None:
    assert criterion_added(parsed([*BASE, *TWO])) == Rules(
        "a state", "an action", ("one rule", "another rule")
    )


def test_a_story_of_two_rules_is_added() -> None:
    outcome = added([*BASE, *TWO])
    assert (outcome.status, outcome.out) == (0, "added S-0001\n")


def test_a_rule_beside_a_then_exits_2_naming_both(capsys: pytest.CaptureFixture[str]) -> None:
    assert refused([*BASE, "--then", "another", "--rule", "one rule"], capsys) == (
        2,
        "fgraph add story: error: argument --rule: not allowed with argument --then",
    )


def test_neither_then_nor_rule_exits_2_naming_both(capsys: pytest.CaptureFixture[str]) -> None:
    assert refused(BASE, capsys) == (
        2,
        "fgraph add story: error: one of the arguments --then --rule --case is required",
    )


def test_one_rule_alone_exits_2_with_the_refusal_of_rules() -> None:
    outcome = added([*BASE, "--rule", "one rule"])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: a Then stated in rules takes 2 rules or more, not 1",
    )


def test_a_blank_rule_exits_2_naming_its_number() -> None:
    outcome = added([*BASE, "--rule", "one rule", "--rule", " "])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (2, "fgraph: error: rule 2 is empty")
