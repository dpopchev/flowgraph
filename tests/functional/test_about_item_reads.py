"""S-0329: fgraph about of a work item reads the sources of its commits in one git read.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py, which
records each read of the sources of commits; no timing, no git process.
"""

from pathlib import Path

import pytest

from tests.functional.command import fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
TASKS = 4


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """A repository holding a Story of TASKS Tasks, all completed, each commit of a Task
    changing a source `src/shop/order.py`."""
    fake = FakeGit(tmp_path)
    fgraph_on_fake(["add", "story", "A Story", *CRITERION], tmp_path, fake)
    for number in range(1, TASKS + 1):
        add = ["add", "task", f"Task {number}", "--parent", "S-0001", "--output", "an output"]
        fgraph_on_fake(add, tmp_path, fake)
    fgraph_on_fake(["start", "S-0001"], tmp_path, fake)
    for number in range(1, TASKS + 1):
        task = f"T-{number:04d}"
        fgraph_on_fake(["start", task], tmp_path, fake)
        (tmp_path / "src" / "shop").mkdir(parents=True, exist_ok=True)
        (tmp_path / "src" / "shop" / "order.py").write_text(
            f"class Order:\n    field_{number}: int\n", encoding="utf-8"
        )
        sha = fake.commit_all(tmp_path, f"feat: task {number}", "src/shop/order.py")
        fgraph_on_fake(["complete", task, "--commit", sha], tmp_path, fake)
    fake.source_reads.clear()
    return fake


def test_about_a_work_item_reads_the_sources_of_its_commits_in_one_git_read(
    repo: FakeGit, tmp_path: Path
) -> None:
    fgraph_on_fake(["about", "S-0001"], tmp_path, repo)
    assert len(repo.source_reads) == 1


def test_about_a_work_item_asks_for_the_commit_of_each_of_its_tasks(
    repo: FakeGit, tmp_path: Path
) -> None:
    fgraph_on_fake(["about", "S-0001"], tmp_path, repo)
    assert len(repo.source_reads[0]) == TASKS
