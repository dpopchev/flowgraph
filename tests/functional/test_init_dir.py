"""The criterion of B-0045: `fgraph --dir PATH init` makes the record at PATH.

Every other command reads --dir as the record directory, and init reads it the same way.

Run end to end through `run` on the real files of a directory in tmp_path, outside any git work
tree. The tests are red until the change of B-0045 lands: each carries a strict xfail naming it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(
    strict=True,
    reason="B-0045: fgraph init reads --dir as the directory to make .fgraph/ in",
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)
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


class TestAPathGivenThatIsNotThere:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(["--dir", str(tmp_path / "record"), "init"], tmp_path)

    @XFAIL
    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    @XFAIL
    def test_prints_the_record_at_the_path(self, outcome: Outcome, tmp_path: Path) -> None:
        assert outcome.out == f"record: {tmp_path / 'record'}\n"

    @XFAIL
    def test_makes_the_record_at_the_path(self, outcome: Outcome, tmp_path: Path) -> None:
        assert (tmp_path / "record" / "config.toml").is_file()

    @XFAIL
    def test_makes_no_dot_directory_in_it(self, outcome: Outcome, tmp_path: Path) -> None:
        assert (tmp_path / "record").is_dir() and not (tmp_path / "record" / ".fgraph").exists()


class TestAStoryAddedAtThePathAfterInit:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        record = str(tmp_path / "record")
        fgraph(["--dir", record, "init"], tmp_path)
        return fgraph(["--dir", record, *ADD_STORY], tmp_path)

    @XFAIL
    def test_is_added_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    @XFAIL
    def test_is_listed_under_backlog_by_status(self, added: Outcome, tmp_path: Path) -> None:
        listed = fgraph(["--dir", str(tmp_path / "record"), "status"], tmp_path).out
        assert "S-0001" in listed.split("backlog")[-1]


class TestTheNameEveryCommandLooksFor:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(["--dir", str(tmp_path / ".fgraph"), "init"], tmp_path)

    @XFAIL
    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0


class TestAPathThatIsADirectoryAlready:
    @pytest.fixture
    def held(self, tmp_path: Path) -> Path:
        (tmp_path / "held").mkdir()
        return tmp_path / "held"

    @pytest.fixture
    def outcome(self, held: Path) -> Outcome:
        return fgraph(["--dir", str(held), "init"], held.parent)

    @XFAIL
    def test_is_refused_by_name(self, outcome: Outcome, held: Path) -> None:
        lines = outcome.err.splitlines()
        expected = (
            f"fgraph: error: --dir {held} is a directory already: fgraph init makes the record "
            "at the path --dir names, so name one that is not there"
        )
        assert (outcome.status, lines[-1:]) == (2, [expected])

    @XFAIL
    def test_makes_no_dot_directory_in_it(self, outcome: Outcome, held: Path) -> None:
        assert not (held / ".fgraph").exists()


class TestAPathWhoseParentIsNone:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(["--dir", str(tmp_path / "missing" / "record"), "init"], tmp_path)

    @XFAIL
    def test_is_refused_by_name(self, outcome: Outcome, tmp_path: Path) -> None:
        lines = outcome.err.splitlines()
        expected = (
            f"fgraph: error: --dir names {tmp_path / 'missing' / 'record'}, "
            f"but {tmp_path / 'missing'} is no directory"
        )
        assert (outcome.status, lines[-1:]) == (2, [expected])
