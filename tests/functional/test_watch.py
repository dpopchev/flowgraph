"""The criterion of watch: `fgraph watch` writes what `fgraph status` writes again and again, so a
Story started between two frames is listed under InProgress in the next.

Run end to end on a record in a temporary directory, through the file adapters of the package.
The wait between two frames is a fake that starts the Story, so no test sleeps.
"""

from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "a title", *CRITERION]
ADD_TASK = ["add", "task", "a task title", "--parent", "S-0001", "--output", "an output"]
LONG = "a title that is much longer than a terminal of forty columns is wide"
IN_BACKLOG = "Backlog (1)\n  S-0001  []  a title\nIn Progress (0)\nCompleted (0)\n"
HELD_IN_BACKLOG = IN_BACKLOG.replace("[]", "[1 T]")
IN_PROGRESS = "Backlog (0)\nIn Progress (1)\n  S-0001  0/1 T  a title\nCompleted (0)\n"

# What a terminal reads as: put the cursor home and clear the screen.
CLEAR = "\x1b[H\x1b[2J"

# Wait that many seconds before the next frame.
Wait = Callable[[float], object]


def head(record: Path, held: int = 1) -> str:
    """The head of a frame of a record with no work item completed: its progress, then its path."""
    return f"0/{held} W  2026-01-01 00:00:00+00:00\nrecord: {record / '.fgraph'}\n"


def no_wait(_: float) -> None:
    """The wait of a command that writes no second frame."""


def interrupt(_: float) -> None:
    """The wait the developer ends with Ctrl-C."""
    raise KeyboardInterrupt


def watching(
    argv: Sequence[str],
    cwd: Path,
    wait: Wait = no_wait,
    width: int | None = None,
    height: int | None = None,
) -> Outcome:
    """Run the command in cwd, waiting between two frames by wait, on a terminal of that size.

    Without a width the output is no terminal; without a height no frame is cut to one.
    """
    return fgraph(argv, cwd, wait=wait, width=lambda: width, height=lambda: height)


@pytest.fixture
def six_in_backlog(tmp_path: Path) -> Path:
    """The directory of a record with six Stories in Backlog, one above the top status lists."""
    for _ in range(6):
        watching(ADD_STORY, tmp_path)
    return tmp_path


class TestAStoryInBacklogStartedBetweenTwoFrames:
    @pytest.fixture
    def watched(self, tmp_path: Path) -> Outcome:
        for argv in (ADD_STORY, ADD_TASK):
            watching(argv, tmp_path)
        return watching(
            ["watch", "--count", "2"],
            tmp_path,
            wait=lambda _: watching(["start", "S-0001"], tmp_path),
        )

    def test_watch_exits_with_zero(self, watched: Outcome) -> None:
        assert watched.status == 0

    def test_the_first_frame_lists_the_story_under_backlog(
        self, watched: Outcome, tmp_path: Path
    ) -> None:
        assert watched.out.startswith(head(tmp_path) + HELD_IN_BACKLOG)

    def test_the_next_frame_lists_the_story_under_in_progress(
        self, watched: Outcome, tmp_path: Path
    ) -> None:
        after = watched.out.removeprefix(head(tmp_path) + HELD_IN_BACKLOG)
        assert after == head(tmp_path) + IN_PROGRESS


def test_watch_waits_five_seconds_between_two_frames(tmp_path: Path) -> None:
    waits: list[float] = []
    watching(["watch", "--count", "3"], tmp_path, wait=waits.append)
    assert waits == [5, 5]


def test_watch_waits_the_seconds_given_with_n(tmp_path: Path) -> None:
    waits: list[float] = []
    watching(["watch", "-n", "0.5", "--count", "2"], tmp_path, wait=waits.append)
    assert waits == [0.5]


def test_ctrl_c_ends_watch_with_zero_after_the_frame_written(tmp_path: Path) -> None:
    watching(ADD_STORY, tmp_path)
    watched = watching(["watch"], tmp_path, wait=interrupt)
    assert watched == Outcome(0, head(tmp_path) + IN_BACKLOG, "")


def test_on_a_terminal_a_frame_replaces_the_one_before_it(tmp_path: Path) -> None:
    watching(ADD_STORY, tmp_path)
    watched = watching(["watch", "--count", "2"], tmp_path, width=200)
    frame = head(tmp_path) + IN_BACKLOG
    assert watched.out == f"{CLEAR}{frame}{CLEAR}{frame}"


def test_on_a_terminal_watch_cuts_a_line_to_its_width(tmp_path: Path) -> None:
    watching(["add", "story", LONG, *CRITERION], tmp_path)
    watched = watching(["watch", "--count", "1"], tmp_path, width=40)
    assert watched.out.splitlines()[3] == "  S-0001  []  a title that is much lo..."


def test_on_a_terminal_watch_cuts_a_frame_taller_than_it_and_names_the_lines_left_out(
    six_in_backlog: Path,
) -> None:
    watched = watching(["watch", "--all", "--count", "1"], six_in_backlog, width=200, height=6)
    assert watched.out == (
        f"{CLEAR}{head(six_in_backlog, 6)}Backlog (6)\n  S-0001  []  a title\n... 7 more lines\n"
    )


def test_watch_written_to_no_terminal_lists_a_line_whole(tmp_path: Path) -> None:
    watching(["add", "story", LONG, *CRITERION], tmp_path)
    watched = watching(["watch", "--count", "1"], tmp_path)
    assert watched.out.splitlines()[3] == f"  S-0001  []  {LONG}"


def test_watch_lists_the_first_line_of_the_backlog_then_how_many_more(
    six_in_backlog: Path,
) -> None:
    (six_in_backlog / ".fgraph" / "config.toml").write_text("[status]\nbacklog = 1\n")
    watched = fgraph(
        ["watch", "--count", "1"],
        six_in_backlog,
        wait=no_wait,
        width=lambda: None,
        height=lambda: None,
        load_config=read_config,
    )
    assert watched.out.splitlines()[3:7] == [
        "  S-0001  []  a title",
        "  ... 5 more",
        "  1 can start",
        "  next S-0001",
    ]


def test_watch_all_lists_every_item(six_in_backlog: Path) -> None:
    watched = watching(["watch", "--all", "--count", "1"], six_in_backlog)
    assert watched.out.splitlines()[7:9] == ["  S-0005  []  a title", "  S-0006  []  a title"]


@pytest.mark.parametrize(
    ("argv", "error"),
    [
        (["watch", "-n", "0"], "-n 0 is no positive number of seconds"),
        (["watch", "-n", "-2"], "-n -2 is no positive number of seconds"),
        (["watch", "--count", "0"], "--count 0 is no positive number of frames"),
        (["watch", "--count", "-1"], "--count -1 is no positive number of frames"),
    ],
    ids=["no-seconds", "seconds-below-zero", "no-frame", "frames-below-zero"],
)
def test_a_watch_refused_exits_with_two_and_names_why(
    argv: list[str], error: str, tmp_path: Path
) -> None:
    outcome = watching(argv, tmp_path)
    assert (outcome.status, outcome.out, outcome.err.splitlines()[-1:]) == (
        2,
        "",
        [f"fgraph: error: {error}"],
    )
