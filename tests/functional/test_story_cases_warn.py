"""The warnings of a Story stated in cases, until S-0255 and S-0256 build what they stand for.

On a completed Story stated in cases, `fgraph verify S-0001 --no TEXT` exits 0, prints the answer
then the warning of the Bug, keeps the answer no and files no Bug; `fgraph land` prints the
warning of the run line in place of its run line and exits 0. Run end to end in a temporary
directory, the landing on the fake of the port of git (F-0047#1).
"""

from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph, fgraph_on_fake
from tests.functional.completed_story import ADD_TASK, COMPLETIONS, Argv
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

TEXT = "status listed no reason"
ADD_STORY = [
    "add",
    "story",
    "a title",
    *("--given", "a state", "--when", "an action"),
    *("--case", "one input=>one output", "--case", "an input=>an output"),
]
STANDING_ALONE: tuple[Argv, ...] = (ADD_STORY, ADD_TASK, ["start", "S-0001"], *COMPLETIONS)
BUG_WARNING = (
    "[WARN] not implemented yet: the Bug a no at fgraph verify files for a Then stated in cases\n"
)
RUN_WARNING = "[WARN] not implemented yet: the run line of a Then stated in cases\n"


class TestACompletedStoryStatedInCasesVerifiedNo:
    @pytest.fixture
    def verified(self, tmp_path: Path) -> Outcome:
        """The outcome of a no on a Story stated in cases that stands alone, completed."""
        for argv in STANDING_ALONE:
            fgraph(argv, tmp_path)
        return fgraph(["verify", "S-0001", "--no", TEXT], tmp_path)

    def test_verify_exits_with_zero(self, verified: Outcome) -> None:
        assert verified.status == 0

    def test_verify_prints_the_answer_then_the_warning(self, verified: Outcome) -> None:
        assert verified.out == f"verified S-0001 no\n{BUG_WARNING}"

    def test_show_of_the_story_lists_it_as_verified_no(
        self, verified: Outcome, tmp_path: Path
    ) -> None:
        shown = fgraph(["show", "S-0001"], tmp_path).out
        assert f"  verified     no  2026-01-01 UTC  {TEXT}\n" in shown

    def test_no_bug_is_filed(self, verified: Outcome, tmp_path: Path) -> None:
        assert fgraph(["show", "B-0001"], tmp_path).status == 2


def test_a_story_of_cases_landed_prints_the_warning_in_place_of_its_run_line(
    tmp_path: Path,
) -> None:
    repo = FakeGit(tmp_path / "project")
    checkout = repo.checkout
    config = checkout / ".fgraph" / "config.toml"
    config.parent.mkdir()
    config.write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(checkout, "chore: turn the development on")

    def run(argv: Argv, cwd: Path) -> Outcome:
        return fgraph_on_fake(argv, cwd, repo, record=False, run_check=lambda command, where: 0)

    run(ADD_STORY, checkout)
    add_task = ["add", "task", "a task title", "--parent", "S-0001", "--output", "S-0001.txt"]
    run([*add_task, "--check", "make test"], checkout)
    started = run(["start", "S-0001"], checkout).out.splitlines()[-1]
    worktree = Path(started.split(" in ", 1)[1])
    run(["start", "T-0001"], worktree)
    (worktree / "S-0001.txt").write_text("the work\n", encoding="utf-8")
    done = repo.commit_all(worktree, "feat: do the work")
    run(["complete", "T-0001", "--commit", done], worktree)
    landing = run(["land", "S-0001", "--message", "feat: land S-0001"], checkout)
    assert (landing.status, landing.out.splitlines()[1] + "\n") == (0, RUN_WARNING)
