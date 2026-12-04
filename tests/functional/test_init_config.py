"""The criterion of S-0203: init, set and unset write every key of config.toml.

A key that is set is uncommented with its value; every other is its default commented out under a
line saying what it is for. Run end to end through `run` on the real files of a directory in
tmp_path, outside any git work tree.
"""

import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CONFIG = Path(".fgraph") / "config.toml"
SHOW = ["config", "show"]
SET_BACKLOG = ["config", "set", "status.backlog", "3"]
UNSET_BACKLOG = ["config", "unset", "status.backlog"]
XFAIL = pytest.mark.xfail(
    strict=True, reason="S-0203: init, set and unset write the keys they set, not every key"
)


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


def read(directory: Path) -> str:
    """The text of the config.toml of the record in directory."""
    return (directory / CONFIG).read_text(encoding="utf-8")


def show(directory: Path) -> list[str]:
    """The lines of fgraph config show in directory."""
    return fgraph(SHOW, directory).out.splitlines()


def key_lines(lines: list[str]) -> list[str]:
    """The `key = value` lines of config show, the keys with their value."""
    return [line for line in lines if " = " in line]


@pytest.fixture(scope="module")
def record(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A directory after fgraph init, read before anything is set."""
    directory = tmp_path_factory.mktemp("init")
    fgraph(["init"], directory)
    return directory


@pytest.fixture(scope="module")
def shown(record: Path) -> list[str]:
    """The lines of config show after init."""
    return show(record)


@pytest.fixture(scope="module")
def text(record: Path) -> str:
    """The config.toml after init."""
    return read(record)


@pytest.fixture(scope="module")
def after_set(tmp_path_factory: pytest.TempPathFactory) -> tuple[str, list[str]]:
    """The config.toml and config show after init, then config set status.backlog 3."""
    directory = tmp_path_factory.mktemp("set")
    fgraph(["init"], directory)
    fgraph(SET_BACKLOG, directory)
    return read(directory), show(directory)


@pytest.fixture(scope="module")
def after_unset(tmp_path_factory: pytest.TempPathFactory) -> tuple[str, list[str]]:
    """The config.toml and config show after init, set status.backlog 3, then its unset."""
    directory = tmp_path_factory.mktemp("unset")
    fgraph(["init"], directory)
    fgraph(SET_BACKLOG, directory)
    fgraph(UNSET_BACKLOG, directory)
    return read(directory), show(directory)


def _default_keys() -> list[str]:
    """The `key = value` lines config show prints for a record with no config.toml."""
    with tempfile.TemporaryDirectory() as raw:
        directory = Path(raw)
        (directory / ".fgraph").mkdir()
        return key_lines(show(directory))


ALL_KEYS = _default_keys()
KEYS = pytest.mark.parametrize("key_line", ALL_KEYS, ids=[k.split(" = ")[0] for k in ALL_KEYS])


def commented(key_line: str) -> str:
    """The commented line of a key line of show: the part after its first dot, then its value."""
    return "# " + key_line.split(".", 1)[1]


class TestAfterInit:
    @XFAIL
    @KEYS
    def test_holds_the_default_of_every_key_commented_out(self, text: str, key_line: str) -> None:
        assert commented(key_line) in text.splitlines()

    @XFAIL
    @KEYS
    def test_says_what_each_key_is_for_on_the_line_above_its_default(
        self, text: str, key_line: str
    ) -> None:
        lines = text.splitlines()
        above = lines[lines.index(commented(key_line)) - 1]
        assert above.startswith("# ") and " = " not in above

    @XFAIL
    def test_holds_no_line_that_is_not_a_comment(self, text: str) -> None:
        assert [line for line in text.splitlines() if line and not line.startswith("#")] == []

    def test_shows_the_defaults(self, shown: list[str]) -> None:
        defaults = ALL_KEYS
        assert key_lines(shown) == defaults


class TestAfterSet:
    @XFAIL
    def test_the_file_is_the_text_of_init_with_the_key_uncommented(
        self, text: str, after_set: tuple[str, list[str]]
    ) -> None:
        expected = text.replace("# [status]", "[status]").replace("# backlog = 1", "backlog = 3")
        assert after_set[0] == expected

    def test_show_differs_from_the_defaults_in_the_one_line(
        self, shown: list[str], after_set: tuple[str, list[str]]
    ) -> None:
        changed = [(a, b) for a, b in zip(shown, after_set[1], strict=True) if a != b]
        assert changed == [("status.backlog = 1", "status.backlog = 3")]


class TestAfterUnset:
    def test_the_file_is_the_text_of_init(
        self, text: str, after_unset: tuple[str, list[str]]
    ) -> None:
        assert after_unset[0] == text

    def test_show_is_the_defaults(
        self, shown: list[str], after_unset: tuple[str, list[str]]
    ) -> None:
        assert after_unset[1] == shown


class TestInitOnAHeldRecord:
    def test_exits_with_two_and_leaves_the_file_as_it_was(self, tmp_path: Path) -> None:
        fgraph(["init"], tmp_path)
        before = read(tmp_path)
        assert (fgraph(["init"], tmp_path).status, read(tmp_path)) == (2, before)
