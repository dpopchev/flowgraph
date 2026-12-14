"""The criterion of B-0177: a `--dir` that holds a `.fgraph` record folder names it when refused.

Run in process through `fgraph` on a real directory of tmp_path, outside any git work tree. The
record inside is made by writing its config.toml, never by `fgraph init`.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Effects, Outcome, fgraph

pytestmark = pytest.mark.functional

CONFIG = "[development]\nenabled = false\n"
MAKING: Effects = {"load_config": read_config, "make_dir": Path.mkdir}


def files_of(root: Path) -> dict[Path, bytes]:
    """Every file under root, by its path, with its bytes."""
    return {path: path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """The cwd of the run: an empty directory that holds no .fgraph."""
    path = tmp_path / "work"
    path.mkdir()
    return path


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """The DIR given: a directory that holds only the record folder .fgraph."""
    path = tmp_path / "target"
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(CONFIG)
    return path


@pytest.fixture
def before(target: Path) -> dict[Path, bytes]:
    """The files of the DIR before the run."""
    return files_of(target)


@pytest.fixture
def status(work: Path, target: Path, before: dict[Path, bytes]) -> Outcome:
    """The run, made after before is read."""
    return fgraph(["--dir", str(target), "status"], work, record=False, **MAKING)


class TestStatusGivenADirectoryThatHoldsTheRecordInItsDotDirectory:
    def test_exits_with_two(self, status: Outcome) -> None:
        assert status.status == 2

    @pytest.mark.xfail(strict=True, reason="B-0177: the refusal does not name the record inside")
    def test_names_the_record_inside_in_its_last_line(self, status: Outcome, target: Path) -> None:
        expected = (
            f"fgraph: error: --dir {target} holds no record: no config.toml and no items in it; "
            f"its record is {target}/.fgraph"
        )
        assert status.err.splitlines()[-1] == expected

    def test_changes_no_file(
        self, status: Outcome, target: Path, before: dict[Path, bytes]
    ) -> None:
        assert files_of(target) == before
