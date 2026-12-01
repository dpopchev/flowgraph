"""The criterion of B-0054: a `--dir` that holds no record is refused, nothing read or written.

Run end to end through `run` on real directories of tmp_path, outside any git work tree. The
records are made by writing files, never by `fgraph init`, so the tests hold wherever init puts it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0054: --dir takes a directory that holds no record"
)
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CONFIG = "[development]\nenabled = false\n"
ADD_STORY = [
    "add",
    "story",
    "Raise the Stories fgraph lists from 0 to 1",
    "--given",
    "a state",
    "--when",
    "an action",
    "--then",
    "another",
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on its files, outside any git work tree."""
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
        load_config=read_config,
        make_dir=Path.mkdir,
    )
    return Outcome(status, "".join(out), "".join(err))


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """The cwd of every run: an empty directory that holds no .fgraph."""
    path = tmp_path / "work"
    path.mkdir()
    return path


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """The DIR given: an empty directory."""
    path = tmp_path / "target"
    path.mkdir()
    return path


@pytest.fixture
def status(work: Path, target: Path) -> Outcome:
    return fgraph(["--dir", str(target), "status"], work)


@pytest.fixture
def added(work: Path, target: Path) -> Outcome:
    return fgraph(["--dir", str(target), *ADD_STORY], work)


class TestStatusGivenADirectoryThatHoldsNoRecord:
    @XFAIL
    def test_exits_with_two(self, status: Outcome) -> None:
        assert status.status == 2

    @XFAIL
    def test_names_the_directory_in_its_last_line(self, status: Outcome, target: Path) -> None:
        expected = (
            f"fgraph: error: --dir {target} holds no record: no config.toml and no items in it"
        )
        assert status.err.splitlines()[-1] == expected

    @XFAIL
    def test_prints_nothing(self, status: Outcome) -> None:
        assert status.out == ""


class TestAWriteGivenADirectoryThatHoldsNoRecord:
    @XFAIL
    def test_exits_with_two(self, added: Outcome) -> None:
        assert added.status == 2

    @XFAIL
    def test_writes_nothing_in_the_directory(self, added: Outcome, target: Path) -> None:
        assert list(target.iterdir()) == []


class TestADirectoryThatHoldsTheRecordInItsDotDirectory:
    @XFAIL
    def test_is_refused_with_two(self, work: Path, target: Path) -> None:
        (target / ".fgraph").mkdir()
        (target / ".fgraph" / "config.toml").write_text(CONFIG)
        assert fgraph(["--dir", str(target), "status"], work).status == 2


# Guards, no mark: they pass today and must keep passing.
class TestGuards:
    def test_a_directory_with_a_config_is_read(self, work: Path, target: Path) -> None:
        (target / "config.toml").write_text(CONFIG)
        assert fgraph(["--dir", str(target), "status"], work).status == 0

    def test_a_directory_with_items_is_read(self, work: Path, target: Path) -> None:
        (target / "items").mkdir()
        assert fgraph(["--dir", str(target), "status"], work).status == 0

    def test_init_still_makes_a_record_where_none_is_held(self, work: Path) -> None:
        assert fgraph(["init"], work).status == 0
