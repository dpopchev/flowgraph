"""The criterion of S-0267: fgraph shortfall lists the docs that no live standing line governs.

Run end to end on a record in a temporary directory, through the file adapters of the package; no
git is opened, so the work tree of the record is the directory holding it.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
STORY = ["add", "story", "the story", *CRITERION, "--about", "gate"]
GOVERNED = "docs/guide.md"
FREE = "docs/ops.md"
HEADINGS = "item-about-no-term (0)\nterm-nothing-is-about (0)\nstanding-line-no-file-no-term (0)\n"
PATH_GONE_EMPTY = "standing-line-path-gone (0)\n"
NO_SRC = "nothing was read under src/: term-no-module and package-no-term list nothing\n"


def standing(*governs: str) -> list[str]:
    """The arguments of a standing decision on S-0001 about the gate, governing the paths given."""
    paths = [each for path in governs for each in ("--governs", path)]
    head = ["note", "S-0001", "--decision", "a rule", "--mark", "standing", "--about", "gate"]
    return [*head, *paths]


def docs_record(cwd: Path, *docs: str) -> Path:
    """A record with the term gate and the story S-0001, and each doc written under a heading."""
    fgraph(TERM, cwd)
    fgraph(STORY, cwd)
    for doc in docs:
        (cwd / doc).parent.mkdir(parents=True, exist_ok=True)
        (cwd / doc).write_text(f"# {Path(doc).stem.title()}\n", encoding="utf-8")
    return cwd


def test_a_doc_no_standing_line_governs_is_listed_by_its_path_and_heading(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED, FREE)
    fgraph(standing(GOVERNED), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        "doc-no-standing-line (1)\n  docs/ops.md  Ops\nterm-no-module (0)\npackage-no-term (0)\n"
        + NO_SRC
    )


def test_a_doc_a_standing_line_governs_is_not_listed(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED, FREE)
    fgraph(standing(GOVERNED), tmp_path)
    assert "  docs/guide.md" not in fgraph(["shortfall"], tmp_path).out


def test_a_doc_under_a_folder_a_standing_line_governs_is_not_listed(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED, FREE)
    fgraph(standing("docs/"), tmp_path)
    assert "doc-no-standing-line (0)\n" in fgraph(["shortfall"], tmp_path).out


def test_a_doc_with_no_heading_is_listed_by_its_path_alone(tmp_path: Path) -> None:
    docs_record(tmp_path)
    (tmp_path / "README.md").write_text("no heading here\n", encoding="utf-8")
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        "doc-no-standing-line (1)\n  README.md\nterm-no-module (0)\npackage-no-term (0)\n" + NO_SRC
    )


def test_a_file_outside_the_readme_and_docs_is_no_doc(tmp_path: Path) -> None:
    docs_record(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        "doc-no-standing-line (0)\nterm-no-module (0)\npackage-no-term (0)\n"
    )


def test_shortfall_text_prints_the_fifth_kind_after_the_path_gone_kind(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED)
    fgraph(standing(GOVERNED), tmp_path)
    assert fgraph(["shortfall"], tmp_path).out == (
        f"{HEADINGS}{PATH_GONE_EMPTY}doc-no-standing-line (0)\n"
        "term-no-module (0)\npackage-no-term (0)\n" + NO_SRC
    )


def test_shortfall_json_has_seven_kinds(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED, FREE)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert len(json.loads(listed.out)["kinds"]) == 7


def test_shortfall_json_lists_the_fifth_kind_with_the_doc_no_line_governs(tmp_path: Path) -> None:
    docs_record(tmp_path, GOVERNED, FREE)
    fgraph(standing(GOVERNED), tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert json.loads(listed.out)["kinds"][4] == {
        "kind": "doc-no-standing-line",
        "found": [{"bucket": None, "subject": FREE, "title": "Ops"}],
    }
