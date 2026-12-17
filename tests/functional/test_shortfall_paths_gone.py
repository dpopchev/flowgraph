"""The criterion of S-0246: fgraph shortfall lists the live standing lines whose path is gone.

Run end to end on a record in a temporary directory, through the file adapters of the package; no
git is opened, so the work tree of the record is the directory holding it.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
STORY = ["add", "story", "the story", *CRITERION, "--about", "gate"]
GONE = "src/gone.py"
GATE = "src/gate.py"
HEADINGS = "item-about-no-term (0)\nterm-nothing-is-about (0)\nstanding-line-no-file-no-term (0)\n"
NO_SRC = "nothing was read under src/: term-no-module and package-no-term list nothing\n"
EMPTY = (
    f"{HEADINGS}standing-line-path-gone (0)\ndoc-no-standing-line (0)\n"
    "term-no-module (0)\npackage-no-term (0)\n"
)
EMPTY_NO_SRC = EMPTY + NO_SRC
LISTED = (
    f"{HEADINGS}standing-line-path-gone (1)\n  S-0001#1  {GONE}\ndoc-no-standing-line (0)\n"
    "term-no-module (0)\npackage-no-term (0)\n" + NO_SRC
)


def standing(*governs: str, extra: tuple[str, ...] = ()) -> list[str]:
    """The arguments of a standing decision on S-0001 about the gate, governing the paths given."""
    paths = [each for path in governs for each in ("--governs", path)]
    head = ["note", "S-0001", "--decision", "a rule", "--mark", "standing", "--about", "gate"]
    return [*head, *paths, *extra]


def record(cwd: Path) -> Path:
    """A record holding the term gate and the story S-0001 about it."""
    fgraph(TERM, cwd)
    fgraph(STORY, cwd)
    return cwd


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under root with its bytes."""
    return {str(path): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_a_standing_line_governing_a_missing_path_is_listed_by_ref_and_path(
    tmp_path: Path,
) -> None:
    record(tmp_path)
    fgraph(standing(GONE), tmp_path)
    listed: Outcome = fgraph(["shortfall"], tmp_path)
    assert (listed.status, listed.out) == (0, LISTED)


def test_a_path_that_exists_is_not_listed(tmp_path: Path) -> None:
    record(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / GATE).write_text("x\n", encoding="utf-8")
    fgraph(standing(GATE), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out == EMPTY


def test_a_folder_that_exists_named_with_a_trailing_slash_is_not_listed(tmp_path: Path) -> None:
    record(tmp_path)
    (tmp_path / "docs").mkdir()
    fgraph(standing("docs/"), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out == EMPTY_NO_SRC


def test_a_path_named_twice_in_one_line_is_listed_once(tmp_path: Path) -> None:
    record(tmp_path)
    fgraph(standing(GONE, GONE), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out == LISTED


def test_a_superseded_line_is_not_listed(tmp_path: Path) -> None:
    record(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / GATE).write_text("x\n", encoding="utf-8")
    fgraph(standing(GONE), tmp_path)
    fgraph(standing(GATE, extra=("--supersedes", "S-0001#1")), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out == EMPTY


def test_an_open_line_is_not_listed(tmp_path: Path) -> None:
    record(tmp_path)
    fgraph(
        [
            "note",
            "S-0001",
            "--decision",
            "a rule",
            "--mark",
            "open",
            "--about",
            "gate",
            "--governs",
            GONE,
        ],
        tmp_path,
    )
    assert fgraph(["shortfall"], tmp_path).out == EMPTY_NO_SRC


def test_a_line_of_a_removed_item_is_listed_whatever_its_bucket(tmp_path: Path) -> None:
    record(tmp_path)
    fgraph(standing(GONE), tmp_path)
    fgraph(["remove", "S-0001", "--reason", "not wanted"], tmp_path)
    assert f"  S-0001#1  {GONE}\n" in fgraph(["shortfall"], tmp_path).out


def test_shortfall_json_lists_the_kind_with_the_line_and_its_path(tmp_path: Path) -> None:
    record(tmp_path)
    fgraph(standing(GONE), tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    kinds = json.loads(listed.out)["kinds"]
    assert kinds[3] == {
        "kind": "standing-line-path-gone",
        "found": [{"bucket": None, "subject": "S-0001#1", "title": GONE}],
    }


def test_shortfall_writes_nothing(tmp_path: Path) -> None:
    record(tmp_path)
    fgraph(standing(GONE), tmp_path)
    before = tree_bytes(tmp_path)
    fgraph(["shortfall"], tmp_path)
    assert tree_bytes(tmp_path) == before
