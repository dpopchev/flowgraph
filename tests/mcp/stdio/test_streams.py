"""The text two calls at once write on sys.stderr is each its own, and the stream is put back."""

import io
import sys
import threading

import pytest

from flowgraph.mcp.streams import taking

pytestmark = pytest.mark.edge

WAIT = 10


def test_two_calls_at_once_take_each_the_text_of_its_own_thread() -> None:
    inside = threading.Barrier(2, timeout=WAIT)
    taken = {name: io.StringIO() for name in ("a", "b")}

    def run(name: str) -> None:
        with taking(io.StringIO(), taken[name]):
            inside.wait()
            print(f"from {name}", file=sys.stderr)
            inside.wait()

    threads = [threading.Thread(target=run, args=(name,)) for name in taken]
    for each in threads:
        each.start()
    for each in threads:
        each.join(WAIT)
    assert {name: text.getvalue() for name, text in taken.items()} == {
        "a": "from a\n",
        "b": "from b\n",
    }


def test_the_streams_are_put_back_when_the_first_call_leaves_last() -> None:
    before = (sys.stdout, sys.stderr)
    with taking(io.StringIO(), io.StringIO()):
        with taking(io.StringIO(), io.StringIO()):
            pass
        assert sys.stderr is not before[1]
    assert (sys.stdout, sys.stderr) == before


def test_a_thread_of_no_call_writes_to_the_stream_as_it_was(
    capsys: pytest.CaptureFixture[str],
) -> None:
    entered = threading.Event()
    left = threading.Event()

    def call() -> None:
        with taking(io.StringIO(), io.StringIO()):
            entered.set()
            assert left.wait(WAIT)

    thread = threading.Thread(target=call)
    thread.start()
    assert entered.wait(WAIT)
    print("outside", file=sys.stderr)
    left.set()
    thread.join(WAIT)
    assert capsys.readouterr().err == "outside\n"
