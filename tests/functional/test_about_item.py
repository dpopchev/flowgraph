"""The criterion of S-0073: fgraph about lists the links of a work item, each under its relation.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
GATE = ["add", "term", "gate", "--means", "a check before a landing"]
FEATURE = ["add", "feature", "a feature title", "--criterion", "a developer sees it"]
FIRST = ["add", "story", "the first title", *CRITERION]
STORY = [
    *("add", "story", "the story title", *CRITERION),
    *("--parent", "F-0001", "--depends-on", "S-0001", "--about", "gate"),
]
NOTE = ["note", "S-0002", "--finding", "a thing learned"]


class TestAStoryWithAFeatureADependencyATermAndAKnowledgeLine:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        for argv in (GATE, FEATURE, FIRST, STORY, NOTE):
            fgraph(argv, tmp_path)
        return fgraph(["about", "S-0002"], tmp_path)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_feature_of_the_story(self, about: Outcome) -> None:
        assert "feature (1)\n    F-0001  backlog  a feature title\n" in about.out

    def test_about_lists_the_work_item_it_depends_on(self, about: Outcome) -> None:
        assert "depends on (1)\n    S-0001  backlog  the first title\n" in about.out

    def test_about_lists_its_term(self, about: Outcome) -> None:
        assert "terms (1)\n    gate  a check before a landing\n" in about.out

    def test_about_lists_its_knowledge_line(self, about: Outcome) -> None:
        assert (
            "knowledge (1)\n    finding  2026-01-01 UTC  S-0002#1  a thing learned\n" in about.out
        )
