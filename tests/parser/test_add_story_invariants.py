"""The option --invariant of add story: one of --then and --invariant, two invariants or more."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store
from flowgraph.criterion import Invariants
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added
from flowgraph.store.queue import make_queue
from flowgraph.story import StoryState, story_row
from flowgraph.work_item import work_item_detail
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.edge

CWD = Path("/work")
BASE = ["add", "story", "a title", "--given", "a state", "--when", "an action"]
TWO = ["--invariant", "one invariant", "--invariant", "another invariant"]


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


def test_two_invariants_state_the_then_of_the_story_in_invariants() -> None:
    assert criterion_added(parsed([*BASE, *TWO])) == Invariants(
        "a state", "an action", ("one invariant", "another invariant")
    )


def test_a_story_of_two_invariants_is_added() -> None:
    outcome = added([*BASE, *TWO])
    assert (outcome.status, outcome.out) == (0, "added S-0001\n")


def test_an_invariant_beside_a_then_exits_2_naming_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert refused([*BASE, "--then", "another", "--invariant", "one invariant"], capsys) == (
        2,
        "fgraph add story: error: argument --invariant: not allowed with argument --then",
    )


def test_neither_then_nor_invariant_exits_2_naming_both(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert refused(BASE, capsys) == (
        2,
        "fgraph add story: error: one of the arguments --then --invariant --case is required",
    )


def test_one_invariant_alone_exits_2_with_the_refusal_of_invariants() -> None:
    outcome = added([*BASE, "--invariant", "one invariant"])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: a Then stated in invariants takes 2 invariants or more, not 1",
    )


def test_a_blank_invariant_exits_2_naming_its_number() -> None:
    outcome = added([*BASE, "--invariant", "one invariant", "--invariant", " "])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: invariant 2 is empty",
    )
