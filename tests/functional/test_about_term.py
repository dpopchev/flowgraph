"""The criterion of S-0074: fgraph about a term lists what is about the terms under it, marked.

Run end to end on a record in a temporary directory, through the file adapters of the package.
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
STORY = ["add", "story", "the story title", *CRITERION]
STEPS = [
    ["add", "term", "gate", "--means", "a check before a landing"],
    ["add", "term", "lane", "--means", "a gate of one work item"],
    ["relate", "lane", "part-of", "gate"],
    [*STORY, "--about", "lane"],
    ["note", "S-0001", "--finding", "a thing learned about the whole", "--about", "gate"],
    ["note", "S-0001", "--finding", "a thing learned about the part", "--about", "lane"],
]


class TestATermWithAPartAboutWhichALineWasNoted:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        for argv in STEPS:
            fgraph(argv, tmp_path)
        return fgraph(["about", "gate"], tmp_path)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_line_about_the_whole_unmarked(self, about: Outcome) -> None:
        assert (
            "    finding  2026-01-01 UTC  S-0001#1  a thing learned about the whole  (about gate)\n"
            in about.out
        )

    def test_about_lists_the_line_about_the_part_marked_with_the_part(self, about: Outcome) -> None:
        assert "S-0001#2  a thing learned about the part  (about lane)  (via lane)\n" in about.out

    def test_about_lists_the_story_about_the_part_marked_with_the_part(
        self, about: Outcome
    ) -> None:
        assert "  items  S-0001  (via lane)\n" in about.out

    def test_about_lists_the_meaning_of_the_term(self, about: Outcome) -> None:
        assert "  means  a check before a landing\n" in about.out

    def test_about_lists_the_part_of_the_term_in_its_relations(self, about: Outcome) -> None:
        assert "  parts  lane\n" in about.out


class TestAWordThatIsNoIdAndNoTerm:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        return fgraph(["about", "nope"], tmp_path)

    def test_about_exits_with_two(self, about: Outcome) -> None:
        assert about.status == 2

    def test_about_names_the_ids_and_the_term_it_is_neither(self, about: Outcome) -> None:
        said = "'nope' is no Story, Upkeep, Bug, Spike or Feature id, no term in the record"
        said += " and no file\n"
        assert about.err.endswith(said)


class TestATermAboutWhichACompletedStoryChangedAFile:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        repo = FakeGit(tmp_path / "project")
        top = repo.checkout
        for argv in [
            ["add", "term", "shipment", "--means", "a parcel on its way"],
            [*STORY, "--about", "shipment"],
            ["add", "task", "a task", "--parent", "S-0001", "--output", "an output"],
            ["start", "S-0001"],
            ["start", "T-0001"],
        ]:
            fgraph_on_fake(argv, top, repo)
        (top / "shipment.py").write_text("class Shipment: ...\n", encoding="utf-8")
        task = repo.commit_all(top, "feat: add the shipment", "shipment.py")
        fgraph_on_fake(["complete", "T-0001", "--commit", task], top, repo)
        fgraph_on_fake(["complete", "S-0001", "--commit", task], top, repo)
        return fgraph_on_fake(["about", "shipment"], top, repo)

    def test_about_exits_with_zero(self, about: Outcome) -> None:
        assert about.status == 0

    def test_about_lists_the_file_with_the_story_that_changed_it(self, about: Outcome) -> None:
        assert "  files (1)\n    shipment.py  (S-0001)\n" in about.out


class TestATermWhoseCommitAlsoChangedTheRecord:
    @pytest.fixture
    def about(self, tmp_path: Path) -> Outcome:
        repo = FakeGit(tmp_path / "project")
        top = repo.checkout
        for argv in [
            ["add", "term", "shipment", "--means", "a parcel on its way"],
            [*STORY, "--about", "shipment"],
            ["add", "task", "a task", "--parent", "S-0001", "--output", "an output"],
            ["start", "S-0001"],
            ["start", "T-0001"],
        ]:
            fgraph_on_fake(argv, top, repo)
        (top / "shipment.py").write_text("class Shipment: ...\n", encoding="utf-8")
        record = top / ".fgraph" / "items" / "S-0001.toml"
        record.write_text(record.read_text(encoding="utf-8") + "# landed\n", encoding="utf-8")
        task = repo.commit_all(
            top, "feat: add the shipment", "shipment.py", ".fgraph/items/S-0001.toml"
        )
        fgraph_on_fake(["complete", "T-0001", "--commit", task], top, repo)
        fgraph_on_fake(["complete", "S-0001", "--commit", task], top, repo)
        return fgraph_on_fake(["about", "shipment"], top, repo)

    def test_about_lists_no_file_of_the_record(self, about: Outcome) -> None:
        assert "  files (1)\n    shipment.py  (S-0001)\n" in about.out
