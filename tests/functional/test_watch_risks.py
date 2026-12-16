"""A frame of `fgraph watch` holds the block of the open Risks as `fgraph status` prints it.

Run end to end through `run` on the files of a record in a temporary directory.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional import command
from tests.functional.command import Outcome

pytestmark = pytest.mark.functional

CLEAR = "\x1b[H\x1b[2J"
STORY = ("add", "story", "A story", "--given", "a", "--when", "b", "--then", "c")
RECORD = (
    STORY,
    ("add", "risk", "The cache goes stale", "--trigger", "t", "--impact", "i"),
    ("add", "risk", "The push is refused", "--trigger", "t", "--impact", "i"),
    ("add", "risk", "The disk is full", "--trigger", "t", "--impact", "i"),
    ("add", "risk", "The host is gone", "--trigger", "t", "--impact", "i"),
    ("complete", "R-0003", "--answer", "accepted", "--decision", "kept as is"),
    ("remove", "R-0004", "--reason", "not real"),
)
BLOCK = "Risks (2)\n  R-0001  The cache goes stale\n  R-0002  The push is refused\n"


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A directory whose record holds a Story, two open Risks, a completed and a removed one."""
    command.runs(tmp_path, *RECORD, load_config=read_config)
    return tmp_path


def frame(held: Path, *argv: str, height: int | None = None, width: int | None = None) -> Outcome:
    """The run of fgraph watch with one frame, on a terminal of that size when there is one."""
    return command.fgraph(
        ("watch", "--count", "1", *argv),
        held,
        load_config=read_config,
        wait=lambda _: None,
        width=lambda: width,
        height=lambda: height,
    )


def body(outcome: Outcome) -> str:
    """The frame without its two head lines."""
    return "".join(outcome.out.splitlines(keepends=True)[2:])


def test_a_frame_lists_what_status_lists_the_block_of_the_open_risks_first(held: Path) -> None:
    watched = frame(held)
    printed = command.fgraph(("status",), held, load_config=read_config)
    assert (body(watched), watched.err) == (printed.out, "")
    assert body(watched).startswith(BLOCK + "Backlog (1)\n")


def test_the_block_is_in_the_frame_whatever_the_buckets_of_watch_name(held: Path) -> None:
    command.runs(held, ("config", "set", "watch.buckets", "completed"), load_config=read_config)
    assert body(frame(held)) == BLOCK + "Completed (1)\n  R-0003  accepted  The disk is full\n"


def test_the_board_of_a_frame_holds_the_block_above_its_columns(held: Path) -> None:
    assert body(frame(held, "--board")).startswith(BLOCK + "Backlog (1)")


def test_no_risk_is_counted_in_the_progress_of_the_head(held: Path) -> None:
    assert frame(held).out.startswith("0/1 W  ")


@pytest.mark.parametrize(("height", "kept"), [(4, 2), (6, 4), (7, 5)])
def test_a_frame_cut_to_the_height_keeps_the_head_and_the_block_before_the_backlog(
    height: int, kept: int, held: Path
) -> None:
    cut = frame(held, height=height, width=200).out.removeprefix(CLEAR).splitlines(keepends=True)
    whole = frame(held).out.splitlines(keepends=True)
    assert cut == [*whole[:kept], f"... {len(whole) - kept} more lines\n"]
    assert [line for line in cut if line.startswith("Backlog")] == []
