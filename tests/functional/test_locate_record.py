"""The criterion of the record lookup: `fgraph` names its record, or fails naming the flag."""

from collections.abc import Collection, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Never

import pytest

from flowgraph.cli import Store
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CWD = Path("/work")
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def never_read(*_: object) -> Never:
    """The read of one Story, which the record lookup never asks for."""
    raise AssertionError("no Story is read one by one here")


def stored(argv: Sequence[str], *existing: str) -> Outcome:
    """Run the command in CWD, where only the named entries are directories."""
    dirs: Collection[Path] = {CWD / name for name in existing}
    return fgraph(
        argv,
        CWD,
        record=False,
        is_dir=lambda path: path in dirs,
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
    )


class TestWithTheDotDirectory:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored([], ".fgraph", "fgraph")

    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    def test_shows_the_help_menu(self, outcome: Outcome) -> None:
        assert outcome.out.startswith("usage: fgraph ")

    def test_names_the_dot_directory(self, outcome: Outcome) -> None:
        assert outcome.out.endswith("record: /work/.fgraph\n")


class TestWithThePlainDirectory:
    def test_names_the_plain_directory(self) -> None:
        assert stored([], "fgraph").out.endswith("record: /work/fgraph\n")


class TestWithTheDirectoryGiven:
    def test_names_the_directory_given(self) -> None:
        assert stored(["--dir", "/work/other"], ".fgraph", "other").out.endswith(
            "record: /work/other\n"
        )


class TestWithoutARecord:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored([])

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_both_directories_and_the_flag(self, outcome: Outcome) -> None:
        assert outcome.err.endswith(
            "fgraph: error: no .fgraph/ or fgraph/ in /work"
            " -- run fgraph init, or pass --dir PATH\n"
        )

    def test_writes_no_output(self, outcome: Outcome) -> None:
        assert outcome.out == ""


class TestWithAGivenPathThatIsNoDirectory:
    @pytest.fixture
    def outcome(self) -> Outcome:
        return stored(["--dir", "/work/missing"], ".fgraph")

    def test_exits_with_two(self, outcome: Outcome) -> None:
        assert outcome.status == 2

    def test_names_the_path_given(self, outcome: Outcome) -> None:
        assert outcome.err.endswith("fgraph: error: --dir /work/missing is no directory\n")
