"""The criterion of S-0213: a line that governs a folder governs every file under it.

Run end to end through `run` on a record in a temporary directory, through the file adapters of
the package; no git is opened, so a --governs path is kept as given and a path is answered by
the lines that govern it.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

TEXT = "the package holds no state"
LINE = f"  decision  2026-01-01 UTC  S-0001#1  {TEXT}  (standing)\n"
GOVERNED = f"Governed by\n{LINE}"
STORY = ["add", "story", "a title", "--given", "a", "--when", "b", "--then", "c"]
TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "changed: src/pkg/module.py holds the gate",
]


def note(governs: str) -> list[str]:
    """The command that notes a standing decision about gate governing the path."""
    return [
        "note",
        "S-0001",
        "--decision",
        TEXT,
        "--mark",
        "standing",
        "--governs",
        governs,
        "--about",
        "gate",
    ]


def built(cwd: Path, governs: str) -> Path:
    """A record with the term gate, a Story with a Task on src/pkg/module.py and the line."""
    argvs = (
        ["add", "term", "gate", "--means", "a check before a landing"],
        STORY,
        TASK,
        note(governs),
    )
    for argv in argvs:
        assert fgraph(argv, cwd).status == 0
    return cwd


def about(cwd: Path, path: str, *options: str) -> str:
    """What `fgraph about PATH` prints, with the options."""
    return fgraph(["about", path, *options], cwd).out


def test_about_a_file_under_the_folder_lists_the_line(tmp_path: Path) -> None:
    assert about(built(tmp_path, "src/pkg"), "src/pkg/module.py") == GOVERNED


def test_about_a_file_under_the_folder_through_lists_the_line(tmp_path: Path) -> None:
    out = about(built(tmp_path, "src/pkg"), "src/pkg/module.py", "--through")
    assert GOVERNED in out


def test_about_a_file_under_the_folder_through_lists_the_term(tmp_path: Path) -> None:
    out = about(built(tmp_path, "src/pkg"), "src/pkg/module.py", "--through")
    assert "  gate  a check before a landing  (S-0001#1 about gate)\n" in out


def test_about_a_file_two_folders_down_lists_the_line(tmp_path: Path) -> None:
    assert about(built(tmp_path, "src/pkg"), "src/pkg/sub/deep.py") == GOVERNED


def test_the_brief_lists_the_line_under_governed_by(tmp_path: Path) -> None:
    built(tmp_path, "src/pkg")
    out = fgraph(["brief", "S-0001"], tmp_path).out
    assert out.partition("Governed by\n")[2].startswith(LINE)


def test_a_folder_with_a_trailing_slash_governs_a_file_under_it(tmp_path: Path) -> None:
    assert about(built(tmp_path, "src/pkg/"), "src/pkg/module.py") == GOVERNED


def test_a_folder_the_disk_does_not_hold_governs_a_path_under_it(tmp_path: Path) -> None:
    assert about(built(tmp_path, "src/nothere"), "src/nothere/module.py") == GOVERNED


def test_a_path_that_shares_letters_with_the_folder_is_not_governed(tmp_path: Path) -> None:
    path = "src/pkgx/other.py"
    assert about(built(tmp_path, "src/pkg"), path) == ""


def test_a_path_beside_the_folder_is_not_governed(tmp_path: Path) -> None:
    path = "src/other.py"
    assert about(built(tmp_path, "src/pkg"), path) == ""


def test_about_the_folder_itself_lists_the_line(tmp_path: Path) -> None:
    assert about(built(tmp_path, "src/pkg"), "src/pkg") == GOVERNED
