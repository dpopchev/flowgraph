"""The criterion of S-0357, its Risks and Inbox part: each block lists 5 lines by default.

7 open Risks and 7 notes in local/inbox list their first 5, then `... 2 more`, the heading
counting all 7; status.risks and status.inbox change the cut, `all` lifts it, `--all` lifts both
and `--backlog` neither. The same cut holds in a frame of fgraph watch, in fgraph context and, for
the Risks, above the columns of fgraph status --board. The JSON keeps every open Risk.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

TERM = ["add", "term", "lane", "--means", "a path of work"]
SEVEN = range(1, 8)
NO_TERMINAL = {"wait": lambda _: None, "width": lambda: None, "height": lambda: None}


def risk(number: int) -> list[str]:
    """The add of the Risk of that number, about the term."""
    title = f"Risk {number} may happen"
    return ["add", "risk", title, "--trigger", "t", "--impact", "i", "--about", "lane"]


@pytest.fixture
def held(tmp_path: Path) -> Path:
    """A record with 7 open Risks and 7 notes in local/inbox."""
    for argv in (TERM, *(risk(number) for number in SEVEN)):
        assert fgraph(argv, tmp_path, load_config=read_config).status == 0
    folder = tmp_path / "local" / "inbox"
    folder.mkdir(parents=True)
    for number in SEVEN:
        (folder / f"2026-12-0{number}-flowgraph-note.md").write_text("a note")
    return tmp_path


def configured(cwd: Path, text: str) -> Path:
    """Write the text as the config.toml of the record in cwd; cwd."""
    (cwd / ".fgraph" / "config.toml").write_text(text)
    return cwd


def run(cwd: Path, argv: Sequence[str]) -> Outcome:
    """Run the command in cwd with the config read from its file, on no terminal."""
    return fgraph(argv, cwd, load_config=read_config, **NO_TERMINAL)  # type: ignore[arg-type]


def block(out: str, heading: str) -> list[str]:
    """The lines of the block of that heading, up to the next line that is not indented."""
    lines = out.splitlines()
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].startswith(" ")), None)
    return lines[start:end]


def shape(lines: list[str]) -> tuple[str, int, str]:
    """The heading of the block, how many lines it lists and its last line."""
    return lines[0], len(lines) - 1 - (lines[-1].startswith("  ... ")), lines[-1]


COMMANDS = [["status"], ["watch", "--count", "1"], ["context"], ["status", "--backlog"]]
IDS = ["status", "watch", "context", "status --backlog"]


@pytest.mark.parametrize("argv", COMMANDS, ids=IDS)
def test_7_risks_list_5_then_2_more(held: Path, argv: list[str]) -> None:
    assert shape(block(run(held, argv).out, "Risks (7)")) == ("Risks (7)", 5, "  ... 2 more")


@pytest.mark.parametrize("argv", COMMANDS, ids=IDS)
def test_7_notes_list_5_then_2_more(held: Path, argv: list[str]) -> None:
    assert shape(block(run(held, argv).out, "Inbox (7)")) == ("Inbox (7)", 5, "  ... 2 more")


@pytest.mark.parametrize("argv", COMMANDS[:3], ids=IDS[:3])
def test_risks_set_to_3_list_3_then_4_more(held: Path, argv: list[str]) -> None:
    configured(held, "[status]\nrisks = 3\n")
    assert shape(block(run(held, argv).out, "Risks (7)")) == ("Risks (7)", 3, "  ... 4 more")


@pytest.mark.parametrize("argv", COMMANDS[:3], ids=IDS[:3])
def test_inbox_set_to_3_list_3_then_4_more(held: Path, argv: list[str]) -> None:
    configured(held, "[status]\ninbox = 3\n")
    assert shape(block(run(held, argv).out, "Inbox (7)")) == ("Inbox (7)", 3, "  ... 4 more")


def test_risks_set_to_all_list_every_one(held: Path) -> None:
    configured(held, '[status]\nrisks = "all"\n')
    assert len(block(run(held, ["status"]).out, "Risks (7)")) == 8


def test_inbox_set_to_all_list_every_one(held: Path) -> None:
    configured(held, '[status]\ninbox = "all"\n')
    assert len(block(run(held, ["status"]).out, "Inbox (7)")) == 8


def test_all_lifts_the_cut_of_the_risks(held: Path) -> None:
    configured(held, "[status]\nrisks = 3\n")
    assert len(block(run(held, ["status", "--all"]).out, "Risks (7)")) == 8


def test_all_lifts_the_cut_of_the_inbox(held: Path) -> None:
    configured(held, "[status]\ninbox = 3\n")
    assert len(block(run(held, ["status", "--all"]).out, "Inbox (7)")) == 8


def test_the_board_lists_5_risks_then_2_more_above_the_columns(held: Path) -> None:
    out = run(held, ["status", "--board"]).out
    assert shape(block(out, "Risks (7)")) == ("Risks (7)", 5, "  ... 2 more")


def test_the_json_keeps_every_open_risk(held: Path) -> None:
    document = json.loads(run(held, ["status", "--format", "json"]).out)
    assert len(document["risks"]) == 7
