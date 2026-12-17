"""A read is answered while a write runs once the write is old enough; writes keep their order.

A write is held by an event the test sets, never by a sleep; the bound is given as a value and the
clock as a function, so no test measures a time (B-0224).
"""

import json
import threading
from collections.abc import Callable, Iterable, Iterator

import pytest

from flowgraph.mcp.closing import CLOSING_TOOLS
from flowgraph.mcp.reads import READ_TOOLS
from flowgraph.mcp.stdio import serve_lines
from flowgraph.mcp.tools import Command, Ran

pytestmark = pytest.mark.edge

WAIT = 10
NEVER = 1_000_000.0
LAND = 2
LAND_AGAIN = 4
STATUS = 3


def call(id_: int, name: str) -> str:
    arguments = {"directory": ".", "id": "U-0001", "message": "chore: land"}
    arguments = arguments if name == "land" else {"directory": "."}
    params = {"name": name, "arguments": arguments}
    return json.dumps({"jsonrpc": "2.0", "id": id_, "method": "tools/call", "params": params})


class Held:
    """A server over lines whose first land waits for the test to let it end."""

    def __init__(self, bound: float | None, clock: Callable[[], float] | None = None) -> None:
        self.bound = bound
        self.clock = clock
        self.release = threading.Event()
        self.status_answered = threading.Event()
        self.replied: list[int] = []
        self.ran: list[str] = []
        self.seen_by_status: list[str] = []
        self.threads: list[threading.Thread] = []
        self.failing = False
        self.landed = 0

    def run_command(self, command: Command) -> Ran:
        name = command.argv[0]
        if name == "status":
            self.seen_by_status = list(self.ran)
            return Ran(0, "{}\n", "")
        self.landed += 1
        if self.landed == 1:
            assert self.release.wait(WAIT)
        self.ran.append(name)
        if self.failing and self.landed == 1:
            raise RuntimeError("boom")
        return Ran(0, "{}\n", "")

    def write(self, text: str) -> None:
        id_ = json.loads(text)["id"]
        self.replied.append(id_)
        if id_ == STATUS:
            self.status_answered.set()

    def serve(self, lines: Iterable[str]) -> int:
        tools = (*READ_TOOLS, *CLOSING_TOOLS)
        extra = {} if self.clock is None else {"clock": self.clock}
        return serve_lines(
            lines,
            self.write,
            tools,
            self.run_command,
            "1",
            lambda: "1",
            read_waits=self.bound,
            **extra,
        )

    def start(self, lines: list[str]) -> None:
        thread = threading.Thread(target=self.serve, args=(lines,))
        self.threads.append(thread)
        thread.start()

    def finish(self) -> None:
        self.release.set()
        for each in self.threads:
            each.join(WAIT)


def test_a_read_is_answered_while_a_write_is_held() -> None:
    held = Held(0)
    held.start([call(LAND, "land"), call(STATUS, "status")])
    assert held.status_answered.wait(WAIT)
    assert held.replied == [STATUS]
    held.finish()


def test_the_write_is_answered_after_the_read_once_it_ends() -> None:
    held = Held(0)
    held.start([call(LAND, "land"), call(STATUS, "status")])
    held.status_answered.wait(WAIT)
    held.finish()
    assert held.replied == [STATUS, LAND]


def test_a_read_behind_a_write_older_than_the_bound_is_answered_before_it() -> None:
    sent_then_read = iter([0.0, 5.0])
    held = Held(2.0, lambda: next(sent_then_read))
    held.start([call(LAND, "land"), call(STATUS, "status")])
    assert held.status_answered.wait(WAIT)
    assert held.replied == [STATUS]
    held.finish()


def test_a_read_behind_a_write_that_ends_within_the_bound_shows_what_it_wrote() -> None:
    held = Held(NEVER)
    held.release.set()
    held.serve([call(LAND, "land"), call(STATUS, "status")])
    assert held.seen_by_status == ["land"]


def test_a_read_behind_two_quick_writes_shows_both() -> None:
    held = Held(NEVER)
    held.release.set()
    held.serve([call(LAND, "land"), call(LAND_AGAIN, "land"), call(STATUS, "status")])
    assert held.seen_by_status == ["land", "land"]


def test_a_read_behind_two_waiting_writes_is_answered_before_both_once_the_bound_passes() -> None:
    held = Held(0)
    held.start([call(LAND, "land"), call(LAND_AGAIN, "land"), call(STATUS, "status")])
    assert held.status_answered.wait(WAIT)
    assert held.replied == [STATUS]
    held.finish()


def test_two_writes_are_answered_in_the_order_read() -> None:
    held = Held(0)
    held.start([call(LAND, "land"), call(LAND_AGAIN, "land")])
    held.finish()
    assert held.replied == [LAND, LAND_AGAIN]


def test_the_next_write_runs_after_a_write_whose_call_raises() -> None:
    held = Held(0)
    held.failing = True
    held.release.set()
    held.serve([call(LAND, "land"), call(LAND_AGAIN, "land")])
    assert held.replied == [LAND, LAND_AGAIN]


def test_the_reply_of_a_write_whose_call_raises_is_an_error() -> None:
    held = Held(0)
    held.failing = True
    held.release.set()
    replies: list[str] = []
    tools = (*READ_TOOLS, *CLOSING_TOOLS)
    lines = [call(LAND, "land")]
    serve_lines(lines, replies.append, tools, held.run_command, "1", lambda: "1", read_waits=0)
    assert json.loads(replies[0])["error"]["message"] == "RuntimeError: boom"


def test_the_reply_of_a_write_is_written_when_the_lines_end_while_it_runs() -> None:
    held = Held(0)

    def lines() -> Iterator[str]:
        yield call(LAND, "land")
        held.release.set()

    held.serve(lines())
    assert held.replied == [LAND]


def test_the_status_is_zero_when_the_lines_end_while_a_write_runs() -> None:
    held = Held(0)

    def lines() -> Iterator[str]:
        yield call(LAND, "land")
        held.release.set()

    assert held.serve(lines()) == 0


def test_with_no_bound_a_call_runs_on_the_thread_that_serves() -> None:
    held = Held(None)
    held.release.set()
    seen: list[threading.Thread] = []
    tools = (*READ_TOOLS, *CLOSING_TOOLS)

    def run(command: Command) -> Ran:
        seen.append(threading.current_thread())
        return Ran(0, "{}\n", "")

    serve_lines([call(LAND, "land")], held.write, tools, run, "1", lambda: "1")
    assert seen == [threading.current_thread()]


def test_with_no_bound_the_replies_come_in_the_order_read() -> None:
    held = Held(None)
    held.release.set()
    held.serve([call(LAND, "land"), call(STATUS, "status")])
    assert held.replied == [LAND, STATUS]


def test_a_tool_that_is_unknown_is_answered_as_an_error_while_a_write_is_held() -> None:
    held = Held(0)
    replies: list[str] = []
    done = threading.Event()

    def write(text: str) -> None:
        replies.append(text)
        done.set()

    tools = (*READ_TOOLS, *CLOSING_TOOLS)
    lines = [call(LAND, "land"), call(5, "nothing")]
    thread = threading.Thread(
        target=serve_lines,
        args=(lines, write, tools, held.run_command, "1", lambda: "1"),
        kwargs={"read_waits": 0},
    )
    thread.start()
    assert done.wait(WAIT)
    held.finish()
    thread.join(WAIT)
    assert json.loads(replies[0])["error"]["message"] == "Unknown tool: nothing"
