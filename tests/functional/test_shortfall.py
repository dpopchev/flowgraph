"""The criterion of S-0230: fgraph shortfall lists the items about no term by bucket, as text.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TERM = ["add", "term", "gate", "--means", "a check before a landing"]
NO_SRC = "nothing was read under src/: term-no-module and package-no-term list nothing\n"


def story(title: str, *extra: str) -> list[str]:
    """The arguments of an add of a story of that title."""
    return ["add", "story", title, *CRITERION, *extra]


def tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under root with its bytes."""
    return {str(path): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


class TestARecordWithItemsAboutNoTermInSeveralBuckets:
    @pytest.fixture
    def record(self, tmp_path: Path) -> Path:
        fgraph(TERM, tmp_path)
        fgraph(story("the first backlog"), tmp_path)
        fgraph(story("the second done"), tmp_path)
        fgraph(story("the third tagged", "--about", "gate"), tmp_path)
        fgraph(story("the fourth removed"), tmp_path)
        fgraph(["add", "task", "a task", "--parent", "S-0002", "--output", "an output"], tmp_path)
        fgraph(["remove", "S-0004", "--reason", "not wanted"], tmp_path)
        fgraph(["start", "S-0002"], tmp_path)
        return tmp_path

    def test_shortfall_lists_each_item_about_no_term_under_its_bucket(self, record: Path) -> None:
        listed = fgraph(["shortfall"], record)
        assert (listed.status, listed.out) == (
            0,
            "item-about-no-term (2)\n"
            "  backlog (1)\n    S-0001  the first backlog\n"
            "  in-progress (1)\n    S-0002  the second done\n"
            "term-nothing-is-about (0)\n"
            "standing-line-no-file-no-term (0)\n"
            "standing-line-path-gone (0)\n"
            "doc-no-standing-line (0)\n"
            "term-no-module (0)\npackage-no-term (0)\n" + NO_SRC,
        )

    def test_shortfall_writes_nothing(self, record: Path) -> None:
        before = tree_bytes(record)
        fgraph(["shortfall"], record)
        assert tree_bytes(record) == before


class TestARecordWithNoItemAboutNoTerm:
    def test_shortfall_prints_the_heading_with_the_count_0(self, tmp_path: Path) -> None:
        fgraph(TERM, tmp_path)
        fgraph(story("tagged", "--about", "gate"), tmp_path)
        listed: Outcome = fgraph(["shortfall"], tmp_path)
        assert listed.out == (
            "item-about-no-term (0)\nterm-nothing-is-about (0)\nstanding-line-no-file-no-term (0)\n"
            "standing-line-path-gone (0)\n"
            "doc-no-standing-line (0)\n"
            "term-no-module (0)\npackage-no-term (0)\n" + NO_SRC
        )
