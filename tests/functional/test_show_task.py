"""The criterion of fgraph show given a Task id: it shows the Task, and names the archive only for
an id the record does not hold.

Given a record that holds the Task T-0001 of the Story S-0001, when the developer shows the Task by
its id, then fgraph prints the Task -- its work item, title, expected output, check and state --
with or without a pointer to the archive of board 1; and an id the record does not hold is named in
the archive by its item file, with no command. Run end to end through `run` on the real files in
tmp_path.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, read_config, run

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TITLE = "a task title"
OUTPUT = "an output"
CHECK = "test -f done"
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
ADD_TASK = ["add", "task", TITLE, "--parent", "S-0001", "--output", OUTPUT, "--check", CHECK]
SET_DEVELOPMENT = ["config", "set", "development.enabled", "true"]
SET_ARCHIVE = ["config", "set", "archive.board", ".board"]
BOARD = {
    "board.toml": "a binding of board 1\n",
    "items/E-007.md": "a closed Epic\n",
    "items/W-123.md": "a closed work item\n",
    "items/T-456.md": "a closed Task\n",
}
ARCHIVE_LINE = (
    "fgraph: error: {old} is in the archive of board 1 at {where} -- read its file: "
    "{where}/items/{old}.md"
)
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0061: show refuses a Task or sends it to the archive"
)


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd on its files, with no git."""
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


def last_line(outcome: Outcome) -> str:
    """The last line of the error output."""
    return outcome.err.strip().splitlines()[-1] if outcome.err.strip() else ""


def archive_line(old: str, project: Path) -> str:
    """The line fgraph says for an old id in the project that holds its archive."""
    return ARCHIVE_LINE.format(old=old, where=project / ".board")


def plain(project: Path) -> None:
    """A record with the development on, the Story S-0001 and its Task T-0001, and no archive."""
    fgraph(["init"], project)
    fgraph(SET_DEVELOPMENT, project)
    fgraph(ADD_STORY, project)
    fgraph(ADD_TASK, project)


def archived(project: Path) -> None:
    """The plain record of a project whose `.board/` of board 1 is set as its archive."""
    for name, text in BOARD.items():
        path = project / ".board" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    plain(project)
    fgraph(SET_ARCHIVE, project)


class TestATaskOfARecordWithNoArchive:
    @XFAIL
    def test_show_of_a_task_id_exits_with_zero(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert fgraph(["show", "T-0001"], tmp_path).status == 0

    @XFAIL
    def test_show_of_a_task_id_names_its_work_item(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert "S-0001" in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_task_id_prints_its_title(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert TITLE in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_task_id_prints_its_expected_output(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert OUTPUT in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_task_id_prints_its_check(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert CHECK in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_task_id_prints_its_state(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert "backlog" in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_task_number_of_three_digits_exits_with_zero(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert fgraph(["show", "T-001"], tmp_path).status == 0

    @XFAIL
    def test_show_of_a_task_number_in_lower_case_exits_with_zero(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert fgraph(["show", "t1"], tmp_path).status == 0

    def test_show_of_an_id_the_record_does_not_hold_exits_with_two(self, tmp_path: Path) -> None:
        plain(tmp_path)
        assert fgraph(["show", "T-0099"], tmp_path).status == 2


class TestATaskOfARecordWithTheArchiveSet:
    @XFAIL
    def test_show_of_a_held_task_id_exits_with_zero(self, tmp_path: Path) -> None:
        archived(tmp_path)
        assert fgraph(["show", "T-0001"], tmp_path).status == 0

    @XFAIL
    def test_show_of_a_held_task_id_prints_its_title(self, tmp_path: Path) -> None:
        archived(tmp_path)
        assert TITLE in fgraph(["show", "T-0001"], tmp_path).out

    @XFAIL
    def test_show_of_a_held_task_number_of_three_digits_exits_with_zero(
        self, tmp_path: Path
    ) -> None:
        archived(tmp_path)
        assert fgraph(["show", "T-001"], tmp_path).status == 0

    @XFAIL
    def test_show_of_an_old_work_item_id_names_its_item_file_and_no_command(
        self, tmp_path: Path
    ) -> None:
        archived(tmp_path)
        outcome = fgraph(["show", "W-123"], tmp_path)
        assert (outcome.status, last_line(outcome)) == (2, archive_line("W-123", tmp_path))

    @XFAIL
    def test_show_of_an_absent_task_id_names_its_item_file_of_three_digits(
        self, tmp_path: Path
    ) -> None:
        archived(tmp_path)
        outcome = fgraph(["show", "T-0099"], tmp_path)
        assert (outcome.status, last_line(outcome)) == (2, archive_line("T-099", tmp_path))

    def test_show_of_the_story_of_the_record_still_prints_the_story(self, tmp_path: Path) -> None:
        archived(tmp_path)
        assert fgraph(["show", "S-0001"], tmp_path).out.startswith("S-0001")
