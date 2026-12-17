"""The criterion of S-0244: fgraph shortfall lists the project terms nothing is about, by name.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
WIDGET = ["add", "term", "widget", "--means", "a part that holds"]
STORY = ["add", "story", "the title", *CRITERION]
TERM_HEADING = "term-nothing-is-about"
# The kinds after the term kind end the output: those of S-0245, S-0246 and S-0267.
LAST_KIND = (
    "standing-line-no-file-no-term (0)\nstanding-line-path-gone (0)\ndoc-no-standing-line (0)\n"
    "term-no-module (0)\npackage-no-term (0)\n"
    "nothing was read under src/: term-no-module and package-no-term list nothing\n"
)


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under root with its bytes."""
    return {str(path): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_a_project_term_nothing_is_about_is_listed_with_its_meaning(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    listed = fgraph(["shortfall"], tmp_path)
    assert (listed.status, listed.out) == (
        0,
        "item-about-no-term (0)\nterm-nothing-is-about (1)\n  widget  a part that holds\n"
        + LAST_KIND,
    )


def test_a_term_an_item_is_about_is_not_listed(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    fgraph([*STORY, "--about", "widget"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(f"{TERM_HEADING} (0)\n{LAST_KIND}")


def test_a_term_a_knowledge_line_is_about_is_not_listed(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    fgraph(STORY, tmp_path)
    fgraph(["note", "S-0001", "--finding", "a text", "--about", "widget"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(f"{TERM_HEADING} (0)\n{LAST_KIND}")


def test_a_term_only_a_removed_item_is_about_is_not_listed(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    fgraph([*STORY, "--about", "widget"], tmp_path)
    fgraph(["remove", "S-0001", "--reason", "not wanted"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(f"{TERM_HEADING} (0)\n{LAST_KIND}")


def test_a_term_only_other_terms_relate_to_is_still_listed(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    fgraph(["add", "term", "gadget", "--means", "a test that runs"], tmp_path)
    fgraph(["relate", "widget", "is-a", "gadget"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        f"{TERM_HEADING} (2)\n  gadget  a test that runs\n  widget  a part that holds\n{LAST_KIND}"
    )


def test_a_term_of_the_process_is_never_listed(tmp_path: Path) -> None:
    fgraph(["add", "term", "story", "--means", "a work item"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(f"{TERM_HEADING} (0)\n{LAST_KIND}")


def test_the_terms_are_listed_by_name(tmp_path: Path) -> None:
    fgraph(["add", "term", "zeta", "--means", "the last"], tmp_path)
    fgraph(["add", "term", "alpha", "--means", "the first"], tmp_path)
    assert fgraph(["shortfall"], tmp_path).out.endswith(
        f"{TERM_HEADING} (2)\n  alpha  the first\n  zeta  the last\n{LAST_KIND}"
    )


def test_the_json_lists_each_term_with_no_bucket(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    listed = fgraph(["shortfall", "--format", "json"], tmp_path)
    assert json.loads(listed.out)["kinds"][1] == {
        "kind": TERM_HEADING,
        "found": [{"bucket": None, "subject": "widget", "title": "a part that holds"}],
    }


def test_shortfall_writes_nothing_for_the_terms(tmp_path: Path) -> None:
    fgraph(WIDGET, tmp_path)
    fgraph(["add", "term", "story", "--means", "a work item"], tmp_path)
    before = tree_bytes(tmp_path)
    fgraph(["shortfall"], tmp_path)
    assert tree_bytes(tmp_path) == before
