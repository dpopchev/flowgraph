"""The criterion of S-0271: fgraph shortfall lists the terms no module is named after and the
packages named after no term, read from the folders under src/ with no git.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional


def record(cwd: Path) -> Path:
    """A record of the terms ledger and widgets, with src/app/widget/part.py and src/app/other/."""
    fgraph(["add", "term", "ledger", "--means", "a book of entries"], cwd)
    fgraph(["add", "term", "widgets", "--means", "a part that holds"], cwd)
    (cwd / "src/app/widget").mkdir(parents=True)
    (cwd / "src/app/widget/part.py").write_text("x = 1\n", encoding="utf-8")
    (cwd / "src/app/other").mkdir(parents=True)
    return cwd


def found(cwd: Path, kind: str) -> list[dict[str, object]]:
    """The findings of one kind in the JSON of shortfall."""
    listed = json.loads(fgraph(["shortfall", "--format", "json"], cwd).out)
    return next(each["found"] for each in listed["kinds"] if each["kind"] == kind)


def test_a_term_no_module_is_named_after_is_listed_and_a_matched_term_is_not(
    tmp_path: Path,
) -> None:
    assert found(record(tmp_path), "term-no-module") == [
        {"bucket": None, "subject": "ledger", "title": "a book of entries"}
    ]


def test_a_package_named_after_no_term_is_listed_and_a_matched_package_is_not(
    tmp_path: Path,
) -> None:
    assert [each["subject"] for each in found(record(tmp_path), "package-no-term")] == ["other"]


def test_the_text_prints_both_headings_after_the_doc_kind(tmp_path: Path) -> None:
    out = fgraph(["shortfall"], record(tmp_path)).out
    assert out.endswith(
        "term-no-module (1)\n  ledger  a book of entries\npackage-no-term (1)\n  other\n"
    )


def test_a_record_with_no_src_lists_nothing_under_the_two_kinds(tmp_path: Path) -> None:
    fgraph(["add", "term", "ledger", "--means", "a book of entries"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        "term-no-module (0)\npackage-no-term (0)\n"
        "nothing was read under src/: term-no-module and package-no-term list nothing\n"
    )
