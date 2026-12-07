"""The criterion of B-0054: a `--dir` that holds no record is refused, nothing read or written.

Run end to end through `run` on real directories of tmp_path, outside any git work tree. The
records are made by writing files, never by `fgraph init`, so the tests hold wherever init puts it.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph

pytestmark = pytest.mark.functional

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

MAKING: Effects = {"load_config": read_config, "make_dir": Path.mkdir}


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
    return fgraph(["--dir", str(target), "status"], work, record=False, **MAKING)


@pytest.fixture
def added(work: Path, target: Path) -> Outcome:
    return fgraph(["--dir", str(target), *ADD_STORY], work, record=False, **MAKING)


class TestStatusGivenADirectoryThatHoldsNoRecord:
    def test_exits_with_two(self, status: Outcome) -> None:
        assert status.status == 2

    def test_names_the_directory_in_its_last_line(self, status: Outcome, target: Path) -> None:
        expected = (
            f"fgraph: error: --dir {target} holds no record: no config.toml and no items in it"
        )
        assert status.err.splitlines()[-1] == expected

    def test_prints_nothing(self, status: Outcome) -> None:
        assert status.out == ""


class TestAWriteGivenADirectoryThatHoldsNoRecord:
    def test_exits_with_two(self, added: Outcome) -> None:
        assert added.status == 2

    def test_writes_nothing_in_the_directory(self, added: Outcome, target: Path) -> None:
        assert list(target.iterdir()) == []


class TestADirectoryThatHoldsTheRecordInItsDotDirectory:
    def test_is_refused_with_two(self, work: Path, target: Path) -> None:
        (target / ".fgraph").mkdir()
        (target / ".fgraph" / "config.toml").write_text(CONFIG)
        assert fgraph(["--dir", str(target), "status"], work, record=False, **MAKING).status == 2


# Guards, no mark: they pass today and must keep passing.
class TestGuards:
    def test_a_directory_with_a_config_is_read(self, work: Path, target: Path) -> None:
        (target / "config.toml").write_text(CONFIG)
        assert fgraph(["--dir", str(target), "status"], work, record=False, **MAKING).status == 0

    def test_a_directory_with_items_is_read(self, work: Path, target: Path) -> None:
        (target / "items").mkdir()
        assert fgraph(["--dir", str(target), "status"], work, record=False, **MAKING).status == 0

    def test_init_still_makes_a_record_where_none_is_held(self, work: Path) -> None:
        assert fgraph(["init"], work, record=False, **MAKING).status == 0
