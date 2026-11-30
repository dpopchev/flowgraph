"""The criterion of B-0041: a file of items/ named for one id that holds another is refused.

An `items/S-0003.toml` copied by hand from `S-0001.toml` makes every command exit 2 with one line
naming the file and the two ids, and a note on the id of the name leaves the file of the other
item as it was; a Feature file the same. Run end to end on a record in a temporary directory,
through the file adapters.
"""

import shutil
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
ADD_FEATURE = ["add", "feature", "a title", "--criterion", "a criterion"]
NOTE_STORY = ["note", "S-0003", "--finding", "a finding"]
NOTE_FEATURE = ["note", "F-0002", "--finding", "a finding"]
XFAIL_ITEM = pytest.mark.xfail(
    strict=True, reason="B-0041: a work item file named for another id is read"
)
XFAIL_FEATURE = pytest.mark.xfail(
    strict=True, reason="B-0041: a Feature file named for another id is read"
)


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


def runs(cwd: Path, *argvs: Sequence[str]) -> Outcome:
    """Run each command in cwd in turn; the outcome of the last."""
    outcomes = [fgraph(argv, cwd) for argv in argvs]
    return outcomes[-1]


def refusal(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status and the last line of the error output of a run."""
    return outcome.status, outcome.err.splitlines()[-1:]


def items(cwd: Path, name: str) -> Path:
    """The path of the file `name` of items/ in the record of cwd."""
    return cwd / ".fgraph" / "items" / name


def stories(cwd: Path) -> Path:
    """Add S-0001 and S-0002 in cwd, then copy the file of S-0001 to that of S-0003."""
    runs(cwd, ADD_STORY, ADD_STORY)
    shutil.copyfile(items(cwd, "S-0001.toml"), items(cwd, "S-0003.toml"))
    return items(cwd, "S-0003.toml")


def features(cwd: Path) -> Path:
    """Add F-0001 in cwd, then copy its file to that of F-0002."""
    runs(cwd, ADD_FEATURE)
    shutil.copyfile(items(cwd, "F-0001.toml"), items(cwd, "F-0002.toml"))
    return items(cwd, "F-0002.toml")


def test_a_record_of_files_named_for_their_ids_is_read(tmp_path: Path) -> None:
    runs(tmp_path, ADD_STORY, ADD_STORY)
    assert fgraph(["status"], tmp_path).status == 0


@XFAIL_ITEM
@pytest.mark.parametrize(
    "argv",
    [["status"], ["show", "S-0003"], NOTE_STORY, ADD_STORY],
    ids=["status", "show", "note", "add"],
)
def test_a_work_item_file_named_for_another_id_is_refused(
    tmp_path: Path, argv: Sequence[str]
) -> None:
    path = stories(tmp_path)
    expected = f"fgraph: error: {path} holds no Story: its id is S-0001, not S-0003"
    assert refusal(fgraph(argv, tmp_path)) == (2, [expected])


@XFAIL_ITEM
def test_a_note_on_the_id_of_the_name_leaves_the_other_item_as_it_was(tmp_path: Path) -> None:
    stories(tmp_path)
    before = items(tmp_path, "S-0001.toml").read_text(encoding="utf-8")
    fgraph(NOTE_STORY, tmp_path)
    assert items(tmp_path, "S-0001.toml").read_text(encoding="utf-8") == before


@XFAIL_FEATURE
@pytest.mark.parametrize("argv", [["status"], NOTE_FEATURE], ids=["status", "note"])
def test_a_feature_file_named_for_another_id_is_refused(
    tmp_path: Path, argv: Sequence[str]
) -> None:
    path = features(tmp_path)
    expected = f"fgraph: error: {path} holds no Feature: its id is F-0001, not F-0002"
    assert refusal(fgraph(argv, tmp_path)) == (2, [expected])


@XFAIL_FEATURE
def test_a_note_on_the_id_of_the_name_leaves_the_other_feature_as_it_was(tmp_path: Path) -> None:
    features(tmp_path)
    before = items(tmp_path, "F-0001.toml").read_text(encoding="utf-8")
    fgraph(NOTE_FEATURE, tmp_path)
    assert items(tmp_path, "F-0001.toml").read_text(encoding="utf-8") == before
