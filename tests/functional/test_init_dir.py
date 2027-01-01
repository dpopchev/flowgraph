"""The criterion of B-0045: `fgraph --dir PATH init` makes the record at PATH.

Every other command reads --dir as the record directory, and init reads it the same way.

Run end to end through `run` on the real files of a directory in tmp_path, outside any git work
tree.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph

pytestmark = pytest.mark.functional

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

MAKING: Effects = {"load_config": read_config, "make_dir": Path.mkdir}


class TestAPathGivenThatIsNotThere:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(["--dir", str(tmp_path / "record"), "init"], tmp_path, record=False, **MAKING)

    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0

    def test_prints_the_record_at_the_path(self, outcome: Outcome, tmp_path: Path) -> None:
        last = "fgraph delivery prints what each command of the record runs\n"
        assert outcome.out == f"record: {tmp_path / 'record'}\n{last}"

    def test_makes_the_record_at_the_path(self, outcome: Outcome, tmp_path: Path) -> None:
        assert (tmp_path / "record" / "config.toml").is_file()

    def test_makes_no_dot_directory_in_it(self, outcome: Outcome, tmp_path: Path) -> None:
        assert (tmp_path / "record").is_dir() and not (tmp_path / "record" / ".fgraph").exists()


class TestAStoryAddedAtThePathAfterInit:
    @pytest.fixture
    def added(self, tmp_path: Path) -> Outcome:
        record = str(tmp_path / "record")
        fgraph(["--dir", record, "init"], tmp_path, record=False, **MAKING)
        return fgraph(["--dir", record, *ADD_STORY], tmp_path, record=False, **MAKING)

    def test_is_added_with_zero(self, added: Outcome) -> None:
        assert added.status == 0

    def test_is_listed_under_backlog_by_status(self, added: Outcome, tmp_path: Path) -> None:
        listed = fgraph(
            ["--dir", str(tmp_path / "record"), "status"], tmp_path, record=False, **MAKING
        ).out
        assert "S-0001" in listed.split("backlog")[-1]


class TestTheNameEveryCommandLooksFor:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(
            ["--dir", str(tmp_path / ".fgraph"), "init"], tmp_path, record=False, **MAKING
        )

    def test_exits_with_zero(self, outcome: Outcome) -> None:
        assert outcome.status == 0


class TestAPathThatIsADirectoryAlready:
    @pytest.fixture
    def held(self, tmp_path: Path) -> Path:
        (tmp_path / "held").mkdir()
        return tmp_path / "held"

    @pytest.fixture
    def outcome(self, held: Path) -> Outcome:
        return fgraph(["--dir", str(held), "init"], held.parent, record=False, **MAKING)

    def test_is_refused_by_name(self, outcome: Outcome, held: Path) -> None:
        lines = outcome.err.splitlines()
        expected = (
            f"fgraph: error: --dir {held} is a directory already: fgraph init makes the record "
            "at the path --dir names, so name one that is not there"
        )
        assert (outcome.status, lines[-1:]) == (2, [expected])

    def test_makes_no_dot_directory_in_it(self, outcome: Outcome, held: Path) -> None:
        assert not (held / ".fgraph").exists()


class TestAPathWhoseParentIsNone:
    @pytest.fixture
    def outcome(self, tmp_path: Path) -> Outcome:
        return fgraph(
            ["--dir", str(tmp_path / "missing" / "record"), "init"],
            tmp_path,
            record=False,
            **MAKING,
        )

    def test_is_refused_by_name(self, outcome: Outcome, tmp_path: Path) -> None:
        lines = outcome.err.splitlines()
        expected = (
            f"fgraph: error: --dir names {tmp_path / 'missing' / 'record'}, "
            f"but {tmp_path / 'missing'} is no directory"
        )
        assert (outcome.status, lines[-1:]) == (2, [expected])
