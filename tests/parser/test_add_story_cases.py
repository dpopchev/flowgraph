"""The option --case of add story: one of --then, --invariant and --case, two cases or more."""

import argparse
from collections.abc import Sequence
from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store
from flowgraph.criterion import Case, Cases
from flowgraph.parser.arguments import build_command_line
from flowgraph.parser.stated import criterion_added
from flowgraph.store.queue import make_queue
from flowgraph.story import StoryState, story_row
from flowgraph.work_item import work_item_detail
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.edge

CWD = Path("/work")
BASE = ["add", "story", "a title", "--given", "a state", "--when", "an action"]
TWO = ["--case", "one input=>one output", "--case", "an input => an output"]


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


def test_two_cases_state_the_then_of_the_story_in_cases() -> None:
    assert criterion_added(parsed([*BASE, *TWO])) == Cases(
        "a state",
        "an action",
        (Case("one input", "one output"), Case("an input", "an output")),
    )


def test_a_case_is_split_at_the_first_arrow() -> None:
    cases = criterion_added(parsed([*BASE, "--case", "a=>b=>c", "--case", "d=>e"]))
    assert cases == Cases("a state", "an action", (Case("a", "b=>c"), Case("d", "e")))


def test_a_story_of_two_cases_is_added() -> None:
    outcome = added([*BASE, *TWO])
    assert (outcome.status, outcome.out) == (0, "added S-0001\n")


def test_a_case_with_no_arrow_exits_2_naming_the_option(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert refused([*BASE, "--case", "no arrow"], capsys) == (
        2,
        "fgraph add story: error: argument --case: 'no arrow' is not INPUT=>OUTPUT",
    )


def test_a_case_with_a_blank_output_exits_2_naming_its_number() -> None:
    outcome = added([*BASE, "--case", "one=>two", "--case", "three=> "])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: case 2 output is empty",
    )


def test_one_case_alone_exits_2_with_the_least() -> None:
    outcome = added([*BASE, "--case", "one=>two"])
    assert (outcome.status, outcome.err.splitlines()[-1]) == (
        2,
        "fgraph: error: a Then stated in cases takes 2 cases or more, not 1",
    )


@pytest.mark.parametrize("other", [["--then", "another"], ["--invariant", "one invariant"]])
def test_a_case_beside_another_form_exits_2_naming_both(
    other: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    error = refused([*BASE, *other, "--case", "a=>b"], capsys)[1]
    assert error.startswith("fgraph add story: error: argument --case: not allowed with argument")


def test_none_of_the_three_exits_2_naming_all(capsys: pytest.CaptureFixture[str]) -> None:
    assert refused(BASE, capsys) == (
        2,
        "fgraph add story: error: one of the arguments --then --invariant --case is required",
    )
