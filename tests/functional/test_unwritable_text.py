"""The criterion of B-0042: a text UTF-8 cannot encode is refused before any file is made.

A command given an argument holding a byte that is no UTF-8 gets the decoded text with
surrogateescape; it exits 2 in one line naming the file and the text, leaves no .tmp file in the
record and leaves the file of the item as it was. Run end to end on a record in a temporary
directory, through the file adapters.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "a title", *CRITERION]
BAD = "a t\udcfftle"
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0042: a text that is no UTF-8 ends in a traceback and leaves a .tmp file"
)
REFUSED = [
    pytest.param([], ["add", "story", BAD, *CRITERION], "items/S-0001.toml", id="story"),
    pytest.param(
        [], ["add", "feature", BAD, "--criterion", "a criterion"], "items/F-0001.toml", id="feature"
    ),
    pytest.param([], ["add", "term", "lane", "--means", BAD], "terms/lane.toml", id="term"),
    pytest.param([ADD_STORY], ["note", "S-0001", "--finding", BAD], "items/S-0001.toml", id="note"),
]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`; argparse's exit is the status."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    try:
        status = run(
            argv,
            cwd,
            Path.is_dir,
            out.append,
            err.append,
            open_store=open_files,
            now=lambda: NOW,
            open_git=lambda _: None,
            load_config=read_config,
            run_check=lambda command, directory: 0,
        )
    except SystemExit as refused:  # argparse refuses an option it does not know, before the run
        status = int(str(refused.code))
    return Outcome(status, "".join(out), "".join(err))


def refused(setup: Sequence[Sequence[str]], argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the setup commands, then the refused one, and return the outcome of the refused one."""
    for step in setup:
        fgraph(step, cwd)
    return fgraph(argv, cwd)


@XFAIL
@pytest.mark.parametrize(("setup", "argv", "held"), REFUSED)
def test_refusal_names_the_file_and_the_text(tmp_path: Path, setup, argv, held: str) -> None:
    """The refused command exits 2 with one error line naming the file and the text."""
    outcome = refused(setup, argv, tmp_path)
    path = tmp_path / ".fgraph" / held
    assert (outcome.status, outcome.err.splitlines()[1:]) == (
        2,
        [f"fgraph: error: {path}: {BAD!a} cannot be written as UTF-8"],
    )


@XFAIL
@pytest.mark.parametrize(("setup", "argv", "held"), REFUSED)
def test_refusal_leaves_no_tmp_file(tmp_path: Path, setup, argv, held: str) -> None:
    """No .tmp file is left in the record."""
    refused(setup, argv, tmp_path)
    assert sorted(file.name for file in (tmp_path / ".fgraph").rglob("*.tmp")) == []


@XFAIL
def test_refused_note_leaves_the_item_as_it_was(tmp_path: Path) -> None:
    """The item file of the note refused is the same text as before the command."""
    refused([ADD_STORY], ["note", "S-0001", "--finding", BAD], tmp_path)
    item = tmp_path / ".fgraph" / "items" / "S-0001.toml"
    before = item.read_text(encoding="utf-8")
    refused([], ["note", "S-0001", "--finding", BAD], tmp_path)
    assert item.read_text(encoding="utf-8") == before


def test_utf8_title_is_written(tmp_path: Path) -> None:
    """A title that UTF-8 encodes is written: the command exits 0."""
    assert fgraph(["add", "story", "café", *CRITERION], tmp_path).status == 0
