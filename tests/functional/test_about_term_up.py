"""The criterion of S-0273: fgraph about a term lists what is about the terms above it, marked.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

import json
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STEPS = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a gate of one work item"],
    ["relate", "lane", "part-of", "gate"],
    ["add", "story", "the story of the part", *CRITERION, "--about", "lane"],
    ["add", "story", "the story of the whole", *CRITERION, "--about", "gate"],
    ["note", "S-0001", "--finding", "a thing learned about the part", "--about", "lane"],
    ["note", "S-0002", "--finding", "a thing learned about the whole", "--about", "gate"],
]


def _about(tmp_path: Path, *argv: str) -> Outcome:
    for step in STEPS:
        fgraph(step, tmp_path)
    return fgraph(["about", *argv], tmp_path)


class TestAPartWhoseWholeHoldsALine:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        return _about(tmp_path, "lane")

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_line_about_the_part_unmarked(self, about: Outcome) -> None:
        assert "S-0001#1  a thing learned about the part  (about lane)\n" in about.out

    def test_about_lists_the_line_about_the_whole_marked_with_the_whole(
        self, about: Outcome
    ) -> None:
        assert "S-0002#1  a thing learned about the whole  (about gate)  (via gate)\n" in about.out

    def test_about_lists_the_story_about_the_whole_marked_with_the_whole(
        self, about: Outcome
    ) -> None:
        assert "  items  S-0001, S-0002  (via gate)\n" in about.out


class TestAWholeWhosePartHoldsALine:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        return _about(tmp_path, "gate")

    def test_about_lists_the_line_about_the_whole(self, about: Outcome) -> None:
        assert "S-0002#1  a thing learned about the whole" in about.out

    def test_about_lists_no_line_about_the_part(self, about: Outcome) -> None:
        assert "a thing learned about the part" not in about.out


class TestTheJsonOfAPart:
    def test_json_marks_the_line_about_the_whole_via_the_whole(self, tmp_path: Path) -> None:
        document = json.loads(_about(tmp_path, "lane", "--format", "json").out)
        vias = {line["ref"]: line["via"] for line in document["knowledge"]}
        assert vias == {"S-0001#1": None, "S-0002#1": "gate"}
