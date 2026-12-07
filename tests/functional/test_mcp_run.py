"""The run of fgraph mcp: it serves through the serve it is given and needs no record.

Run through `run` in a directory that holds no record: the store and git are never opened.
"""

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Never

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional


def never(*_: object) -> Never:
    """The store or the git work tree of a record, which fgraph mcp never opens."""
    raise AssertionError("fgraph mcp opens no record")


def stored(argv: Sequence[str], serve: Callable[[], int] | None = None) -> Outcome:
    """Run the command in a directory that holds no record, given that serve when there is one."""
    effects: dict[str, Any] = {} if serve is None else {"serve": serve}
    return fgraph(
        argv,
        Path("/work"),
        record=False,
        is_dir=lambda _: False,
        open_store=never,
        open_git=never,
        **effects,
    )


def test_the_run_returns_the_status_of_serve() -> None:
    assert stored(["mcp"], serve=lambda: 7).status == 7


def test_the_run_writes_no_output() -> None:
    assert stored(["mcp"], serve=lambda: 7).out == ""


def test_the_run_writes_no_error_output() -> None:
    assert stored(["mcp"], serve=lambda: 7).err == ""


def test_a_run_given_no_serve_serves_nothing() -> None:
    with pytest.raises(AssertionError, match="no serve"):
        stored(["mcp"])


def test_the_help_of_mcp_prints_its_usage_and_exits_with_zero() -> None:
    helped = stored(["mcp", "--help"])
    assert (helped.status, helped.out.startswith("usage: fgraph mcp")) == (0, True)
