"""The criterion of B-0044: `fgraph --version` prints `fgraph <version>` and exits 0, no record."""

import contextlib
import io
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store, run

pytestmark = pytest.mark.functional


def never_read(*_: object) -> Never:
    """The read of one Story, which the version never asks for."""
    raise AssertionError("no Story is read one by one here")


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


@pytest.fixture
def outcome() -> Outcome:
    out: list[str] = []
    err: list[str] = []
    stderr = io.StringIO()
    try:
        with contextlib.redirect_stderr(stderr):
            status = run(
                ["--version"],
                Path("/work"),
                lambda _: False,
                out.append,
                err.append,
                open_store=lambda _: Store(
                    find_work_item_rows=lambda _: [],
                    load_work_item=never_read,
                    find_work_item_detail=never_read,
                    find_task_ids=lambda: [],
                    save_work_item=lambda _: None,
                    load_queue=never_read,
                    save_queue=lambda _: None,
                    find_changed_files=lambda: [],
                    restore_files=lambda: None,
                ),
                open_git=lambda _: None,
                now=lambda: datetime(2026, 1, 1, tzinfo=UTC),
                version=lambda: "1.2.3",
            )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    err.append(stderr.getvalue())  # argparse writes its refusal to the error stream itself
    return Outcome(status, "".join(out), "".join(err))


class TestVersionOption:
    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    def test_prints_the_one_line_fgraph_and_the_version(self, outcome: Outcome) -> None:
        assert re.fullmatch(r"fgraph \S+\n", outcome.out) is not None

    def test_prints_the_version_it_is_given(self, outcome: Outcome) -> None:
        assert outcome.out == "fgraph 1.2.3\n"

    def test_writes_nothing_to_the_error_output(self, outcome: Outcome) -> None:
        assert outcome.err == ""
