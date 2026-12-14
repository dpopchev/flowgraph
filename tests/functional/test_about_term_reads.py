"""S-0295: fgraph about a term reads the files of the commits of its items in one git read.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py,
which counts each command that reads the files of commits; no timing, no git process.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ITEMS = 4


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository holding ITEMS Stories about `shipment`, each with a Task, all completed;
    each commit changed `work.txt`."""
    fake = FakeGit(tmp_path)
    fgraph_on_fake(["add", "term", "shipment", "--means", "a parcel on its way"], tmp_path, fake)
    for number in range(1, ITEMS + 1):
        story, task = f"S-{number:04d}", f"T-{number:04d}"
        add = ["add", "story", f"Story {number}", *CRITERION, "--about", "shipment"]
        fgraph_on_fake(add, tmp_path, fake)
        fgraph_on_fake(
            ["add", "task", f"Task {number}", "--parent", story, "--output", "an output"],
            tmp_path,
            fake,
        )
        fgraph_on_fake(["start", story], tmp_path, fake)
        fgraph_on_fake(["start", task], tmp_path, fake)
        for done, name in ((task, "task"), (story, "story")):
            (tmp_path / "work.txt").write_text(f"{name} {number}\n", encoding="utf-8")
            sha = fake.commit_all(tmp_path, f"feat: {name} {number}", "work.txt")
            fgraph_on_fake(["complete", done, "--commit", sha], tmp_path, fake)
    fake.reads.clear()
    return fake


def test_about_a_term_reads_the_commits_in_one_git_read(repo: FakeGit, tmp_path: Path) -> None:
    fgraph_on_fake(["about", "shipment"], tmp_path, repo)
    assert len(repo.reads) == 1


def test_about_a_term_still_lists_the_file_with_every_item_that_changed_it(
    repo: FakeGit, tmp_path: Path
) -> None:
    out = fgraph_on_fake(["about", "shipment"], tmp_path, repo).out
    assert "  files (1)\n    work.txt  (S-0001, S-0002, S-0003, S-0004)\n" in out
