"""The writes of fgraph mcp, one thread for each directory a call names, by its real path (S-0360).

A write is held by an event the test sets and the clock is given, so no test sleeps or starts a
process. The tests of an order wait GRACE seconds, for a write that would run too early and for a
write that ends after a read is sent: the only bounded waits of the file; every other wait ends at
once when the event it waits for is set.
"""

import json
import threading
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

import pytest

from flowgraph.mcp.closing import CLOSING_TOOLS
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.stdio import serve_lines
from flowgraph.mcp.tools import Command, Ran

pytestmark = pytest.mark.edge

TOOLS = (*READ_TOOLS, *CLOSING_TOOLS)
WAIT = 5
GRACE = 0.2
NEVER = 1_000_000.0


def message(id_: int, name: str, arguments: object) -> str:
    params = {"name": name, "arguments": arguments}
    return json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})


def land(id_: int, directory: object) -> str:
    return message(id_, "land", {"directory": directory, "id": f"U-{id_:04d}"})


def status(id_: int, directory: object) -> str:
    return message(id_, "status", {"directory": directory})


class Sides:
    """A server whose land of a directory in `held` waits until the test releases it."""

    def __init__(self, held: Iterable[Path] = ()) -> None:
        self.held = {each.resolve() for each in held}
        self.release = threading.Event()
        self.log: list[str] = []
        self.replied: list[int] = []
        self.answered: dict[int, threading.Event] = {n: threading.Event() for n in range(1, 9)}
        self.seen_by_status: list[str] = []
        self.started: dict[int, threading.Event] = {n: threading.Event() for n in range(1, 9)}
        self.hold_first_for_second = False

    def run_command(self, command: Command) -> Ran:
        if command.argv[0] == "status":
            self.seen_by_status = [line for line in self.log if line.startswith("end")]
            return Ran(0, "{}\n", "")
        id_ = int(command.argv[1].removeprefix("U-"))
        self.log.append(f"start {id_}")
        self.started[id_].set()
        if command.directory.resolve() in self.held:
            assert self.release.wait(WAIT)
        if self.hold_first_for_second and id_ == 1:
            assert self.release.wait(WAIT)
            # The one bounded wait: a second write that starts too early would show here.
            self.started[2].wait(GRACE)
        self.log.append(f"end {id_}")
        if command.directory.is_dir():
            (command.directory / "record.txt").write_text(f"landed {id_}\n")
        return Ran(0, "{}\n", "")

    def write(self, text: str) -> None:
        id_ = json.loads(text)["id"]
        self.replied.append(id_)
        self.answered[id_].set()

    def serve(
        self,
        lines: Iterable[str],
        read_waits: float = NEVER,
        clock: Callable[[], float] | None = None,
    ) -> int:
        extra = {} if clock is None else {"clock": clock}
        return serve_lines(
            lines,
            self.write,
            TOOLS,
            self.run_command,
            "1",
            lambda: "1",
            read_waits=read_waits,
            **extra,
        )

    def serve_apart(self, lines: Iterable[str], read_waits: float = NEVER) -> threading.Thread:
        thread = threading.Thread(target=self.serve, args=(lines, read_waits))
        thread.start()
        return thread


@pytest.fixture
def directories(tmp_path: Path) -> tuple[Path, Path]:
    main, lane = tmp_path / "main", tmp_path / "lane"
    main.mkdir()
    lane.mkdir()
    return main, lane


def test_a_write_on_main_is_answered_before_the_gate_of_a_worktree_ends(
    directories: tuple[Path, Path],
) -> None:
    main, lane = directories
    sides = Sides(held=[lane])
    thread = sides.serve_apart([land(1, str(lane)), land(2, str(main))])
    answered = sides.answered[2].wait(WAIT)
    replied = list(sides.replied)
    sides.release.set()
    thread.join(WAIT)
    assert (answered, replied) == (True, [2])


def test_both_records_are_whole_once_the_gate_ends(directories: tuple[Path, Path]) -> None:
    main, lane = directories
    sides = Sides(held=[lane])
    thread = sides.serve_apart([land(1, str(lane)), land(2, str(main))])
    sides.answered[2].wait(WAIT)
    sides.release.set()
    thread.join(WAIT)
    assert [(each / "record.txt").read_text() for each in (lane, main)] == [
        "landed 1\n",
        "landed 2\n",
    ]


def test_two_writes_naming_one_directory_run_the_second_after_the_first_has_ended(
    directories: tuple[Path, Path],
) -> None:
    main, _ = directories
    sides = Sides()
    sides.hold_first_for_second = True

    def lines() -> Iterator[str]:
        yield land(1, str(main))
        yield land(2, str(main))
        sides.release.set()

    sides.serve(lines())
    assert sides.log == ["start 1", "end 1", "start 2", "end 2"]


@pytest.mark.parametrize("spelling", ["relative", "slash", "link", "dots"])
def test_two_spellings_of_one_directory_share_one_order(
    directories: tuple[Path, Path],
    spelling: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    main, _ = directories
    monkeypatch.chdir(tmp_path)
    link = tmp_path / "link"
    link.symlink_to(main)
    other = {
        "relative": "main",
        "slash": f"{main}/",
        "link": str(link),
        "dots": f"{tmp_path}/lane/../main",
    }[spelling]
    sides = Sides()
    sides.hold_first_for_second = True

    def lines() -> Iterator[str]:
        yield land(1, str(main))
        yield land(2, other)
        sides.release.set()

    sides.serve(lines())
    assert sides.log == ["start 1", "end 1", "start 2", "end 2"]


def test_a_read_sent_after_a_move_of_its_directory_is_answered_with_that_move(
    directories: tuple[Path, Path],
) -> None:
    main, lane = directories
    sides = Sides(held=[main])

    def lines() -> Iterator[str]:
        yield land(1, str(lane))
        yield land(2, str(main))
        # The second bounded wait: the held write ends GRACE seconds after the read is sent.
        threading.Timer(GRACE, sides.release.set).start()
        yield status(3, str(main))

    sides.serve(lines())
    assert sorted(sides.seen_by_status) == ["end 1", "end 2"]


def test_a_read_behind_a_write_of_another_directory_waits_read_waits_as_before(
    directories: tuple[Path, Path],
) -> None:
    main, lane = directories
    sides = Sides(held=[lane])
    sent_then_read = iter([0.0, 5.0])
    thread = threading.Thread(
        target=sides.serve,
        args=([land(1, str(lane)), status(3, str(main))], 2.0, lambda: next(sent_then_read)),
    )
    thread.start()
    answered = sides.answered[3].wait(WAIT)
    replied = list(sides.replied)
    sides.release.set()
    thread.join(WAIT)
    assert (answered, replied) == (True, [3])


@pytest.mark.parametrize("directory", [None, 5, ["x"], "a\0b", "", "no/such/directory"], ids=repr)
def test_a_write_naming_no_directory_or_no_record_is_answered_while_a_gate_is_held(
    directories: tuple[Path, Path], directory: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, lane = directories
    monkeypatch.chdir(lane.parent)
    sides = Sides(held=[lane])
    odd = message(
        2,
        "land",
        {"id": "U-0002"} if directory is None else {"directory": directory, "id": "U-0002"},
    )
    thread = sides.serve_apart([land(1, str(lane)), odd])
    answered = sides.answered[2].wait(WAIT)
    replied = list(sides.replied)
    sides.release.set()
    thread.join(WAIT)
    assert (answered, replied) == (True, [2])


def test_a_write_naming_no_directory_holds_no_write_of_a_directory(
    directories: tuple[Path, Path],
) -> None:
    main, _ = directories
    sides = Sides()
    no_directory = message(1, "land", {"id": "U-0001"})
    assert sides.serve([no_directory, land(2, str(main))]) == 0
    assert sides.replied == [1, 2]


def test_every_call_is_answered_when_the_lines_end_while_two_directories_run(
    directories: tuple[Path, Path],
) -> None:
    main, lane = directories
    sides = Sides(held=[main, lane])

    def lines() -> Iterator[str]:
        yield land(1, str(lane))
        yield land(2, str(main))
        assert sides.started[1].wait(WAIT) and sides.started[2].wait(WAIT)
        sides.release.set()

    status_ = sides.serve(lines(), read_waits=2.0)
    assert (status_, sorted(sides.replied)) == (0, [1, 2])


def test_the_calls_in_flight_in_two_directories_finish_when_the_client_is_gone(
    directories: tuple[Path, Path],
) -> None:
    main, lane = directories
    sides = Sides(held=[main, lane])

    def refusing(text: str) -> None:
        raise BrokenPipeError

    def lines() -> Iterator[str]:
        yield land(1, str(lane))
        yield land(2, str(main))
        assert sides.started[1].wait(WAIT) and sides.started[2].wait(WAIT)
        sides.release.set()

    status_ = serve_lines(
        lines(), refusing, TOOLS, sides.run_command, "1", lambda: "1", read_waits=2.0
    )
    assert (status_, [(each / "record.txt").read_text() for each in (lane, main)]) == (
        0,
        ["landed 1\n", "landed 2\n"],
    )
