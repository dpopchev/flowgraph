"""The criterion of B-0121: a superseded line is listed as such by fgraph brief and fgraph about.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, runs

pytestmark = [pytest.mark.functional, pytest.mark.xfail(strict=True, reason="B-0121")]

FEATURE = ["add", "feature", "feat", "--criterion", "c1"]
STORY = [
    *("add", "story", "s one", "--parent", "F-0001", "--realizes", "1"),
    *("--given", "a", "--when", "b", "--then", "c"),
]


def _notes(item: str) -> list[list[str]]:
    return [
        ["note", item, "--finding", "OLDFIND"],
        ["note", item, "--finding", "NEWFIND", "--supersedes", f"{item}#1"],
    ]


@pytest.fixture
def record(tmp_path: Path) -> Path:
    runs(tmp_path, FEATURE, STORY, *_notes("F-0001"), *_notes("S-0001"))
    return tmp_path


def _json(outcome: Outcome) -> dict:  # type: ignore[type-arg]
    return json.loads(outcome.out)  # type: ignore[no-any-return]


class TestTheBriefOfAStoryWhoseFeatureHasASupersededLine:
    def test_the_text_marks_the_line(self, record: Path) -> None:
        brief = fgraph(["brief", "S-0001"], record)
        assert "OLDFIND  (superseded by F-0001#2)" in brief.out

    def test_the_json_holds_superseded_by(self, record: Path) -> None:
        brief = fgraph(["brief", "S-0001", "--format", "json"], record)
        assert _json(brief)["feature"]["knowledge"][0]["superseded_by"] == ["F-0001#2"]


class TestTheAboutOfAnItemWithASupersededLine:
    @pytest.mark.parametrize("item", ["S-0001", "F-0001"])
    def test_the_text_marks_the_line(self, record: Path, item: str) -> None:
        about = fgraph(["about", item], record)
        assert "OLDFIND  (superseded by" in about.out

    @pytest.mark.parametrize("item", ["S-0001", "F-0001"])
    def test_the_json_holds_superseded_by(self, record: Path, item: str) -> None:
        about = fgraph(["about", item, "--format", "json"], record)
        assert _json(about)["knowledge"][0]["superseded_by"] == [f"{item}#2"]
