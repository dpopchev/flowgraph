"""The criterion of S-0150: one command merges main into the branch of a started work item.

Run end to end through `run` on the fake of the port of git, tests/functional/fake_git.py; no git
process is started (F-0047#1).

One test is kept on the real git, since a fake holds no stash:
test_a_refused_sync_leaves_the_stash_empty runs `fgraph sync` in a real repository whose
identity comes from the environment.
"""

import subprocess
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake, fgraph_on_git
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
ADD_STORY = ["add", "story", "Raise the Stories fgraph lists from 0 to 1", *CRITERION]
ADD_OTHER = ["add", "story", "another title", *CRITERION]
ADD_TASK = [
    "add",
    "task",
    "a task title",
    "--parent",
    "S-0001",
    "--output",
    "an output",
    "--check",
    "make test",
]
BRANCH = "wi/S-0001-raise-the-stories-fgraph"
WORKTREE = Path("project.worktrees") / "S-0001-raise-the-stories-fgraph"
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
CONFLICT = (
    "fgraph: error: main does not merge into {branch}: conflict in {files}"
    " -- nothing is merged, the branch is as it was"
)


def git(cwd: Path, *args: str) -> str:
    """The output of the real git command run in cwd, stripped; for the one kept test."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def commit(repo: FakeGit, cwd: Path, name: str, text: str) -> None:
    """Commit the file of that name holding the text in cwd."""
    (cwd / name).write_text(text, encoding="utf-8")
    repo.commit_all(cwd, f"write {name}", name)


def turn_development_on(repo: FakeGit) -> None:
    """Commit `[development] enabled = true` as the config.toml of the record of the checkout."""
    record = repo.checkout / ".fgraph"
    record.mkdir()
    (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
    repo.commit_all(repo.checkout, "chore: turn the development on")


def last_error(outcome: Outcome) -> tuple[int, list[str]]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1:]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository whose S-0001 is started, its branch one commit ahead of main."""
    repo = FakeGit(tmp_path / "project")
    turn_development_on(repo)
    for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
        fgraph(argv, repo.checkout, repo)
    worktree = tmp_path / WORKTREE
    fgraph(["start", "T-0001"], worktree, repo)
    commit(repo, worktree, "work.txt", "the work\n")
    return repo


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main."""
    return repo.checkout


@pytest.fixture
def worktree(repo: FakeGit, tmp_path: Path) -> Path:
    """The worktree of the branch of S-0001."""
    return tmp_path / WORKTREE


@pytest.fixture
def moved(repo: FakeGit) -> Path:
    """The checkout after main moved: a write of the record and a commit of its own."""
    fgraph(ADD_OTHER, repo.checkout, repo)
    commit(repo, repo.checkout, "main.txt", "main\n")
    return repo.checkout


class TestMainMergedIntoTheBranchOfAStartedStory:
    @pytest.fixture
    def before(self, moved: Path, repo: FakeGit, worktree: Path) -> str:
        return repo.head(worktree).sha

    @pytest.fixture
    def synced(self, before: str, repo: FakeGit, worktree: Path) -> Outcome:
        return fgraph(["sync"], worktree, repo)

    def test_sync_prints_the_merge_at_the_short_sha_of_the_head(
        self, synced: Outcome, repo: FakeGit, worktree: Path
    ) -> None:
        head = repo.head(worktree).sha[:7]
        assert (synced.status, synced.out) == (0, f"merged main into {BRANCH} at {head}\n")

    def test_the_merge_commit_is_worded_after_the_branch(
        self, synced: Outcome, repo: FakeGit, worktree: Path
    ) -> None:
        assert (synced.status, repo.head(worktree).message) == (
            0,
            f"chore: merge main into {BRANCH}",
        )

    def test_the_merge_commit_has_the_branch_and_main_as_its_parents(
        self, synced: Outcome, before: str, repo: FakeGit, worktree: Path
    ) -> None:
        parents = list(repo.head(worktree).parents)
        assert (synced.status, parents) == (0, [before, repo.heads["main"]])

    def test_the_branch_is_one_merge_commit_ahead(
        self, synced: Outcome, before: str, repo: FakeGit, worktree: Path
    ) -> None:
        ahead = repo.head(worktree).parents[0] == before
        assert (synced.status, ahead) == (0, True)

    def test_the_branch_holds_main(self, synced: Outcome, repo: FakeGit) -> None:
        assert (synced.status, repo.holds(BRANCH, repo.heads["main"])) == (0, True)

    def test_the_record_of_main_is_in_the_worktree_and_nothing_is_left_uncommitted(
        self, synced: Outcome, repo: FakeGit, worktree: Path
    ) -> None:
        brought = (worktree / ".fgraph" / "items" / "S-0002.toml").is_file()
        assert (synced.status, brought, repo.uncommitted(worktree)) == (0, True, [])

    def test_main_is_where_it_was(self, moved: Path, repo: FakeGit, worktree: Path) -> None:
        main = repo.heads["main"]
        assert (fgraph(["sync"], worktree, repo).status, repo.heads["main"]) == (0, main)


class TestMainThatConflictsWithTheBranch:
    @pytest.fixture
    def before(self, repo: FakeGit, worktree: Path) -> str:
        commit(repo, repo.checkout, "shared.txt", "main\n")
        commit(repo, worktree, "shared.txt", "branch\n")
        return repo.head(worktree).sha

    @pytest.fixture
    def refused(self, before: str, repo: FakeGit, worktree: Path) -> Outcome:
        return fgraph(["sync"], worktree, repo)

    def test_sync_exits_with_two_naming_the_file_in_conflict(self, refused: Outcome) -> None:
        line = CONFLICT.format(branch=BRANCH, files="shared.txt")
        assert last_error(refused) == (2, [line])

    def test_the_head_and_the_work_tree_are_as_they_were(
        self, refused: Outcome, before: str, repo: FakeGit, worktree: Path
    ) -> None:
        state = (repo.head(worktree).sha, repo.uncommitted(worktree))
        line = CONFLICT.format(branch=BRANCH, files="shared.txt")
        assert (last_error(refused), state) == ((2, [line]), (before, []))

    def test_the_file_in_conflict_reads_as_the_branch_wrote_it(
        self, refused: Outcome, worktree: Path
    ) -> None:
        text = (worktree / "shared.txt").read_text(encoding="utf-8")
        line = CONFLICT.format(branch=BRANCH, files="shared.txt")
        assert (last_error(refused), text) == ((2, [line]), "branch\n")


def test_a_second_file_in_conflict_is_named_too(
    repo: FakeGit, checkout: Path, worktree: Path
) -> None:
    for name in ("shared.txt", "a.txt"):
        commit(repo, checkout, name, "main\n")
        commit(repo, worktree, name, "branch\n")
    line = CONFLICT.format(branch=BRANCH, files="a.txt, shared.txt")
    assert last_error(fgraph(["sync"], worktree, repo)) == (2, [line])


def test_sync_on_main_is_refused(repo: FakeGit, checkout: Path) -> None:
    assert last_error(fgraph(["sync"], checkout, repo)) == (
        2,
        [
            "fgraph: error: fgraph sync runs on the branch of a work item, wi/<id>-<slug>:"
            f" {checkout} is on main"
        ],
    )


def test_sync_on_a_branch_no_work_item_owns_is_refused(repo: FakeGit, checkout: Path) -> None:
    repo.switch(checkout, "topic")
    assert last_error(fgraph(["sync"], checkout, repo)) == (
        2,
        [
            "fgraph: error: fgraph sync runs on the branch of a work item, wi/<id>-<slug>:"
            f" {checkout} is on topic"
        ],
    )


def test_sync_with_the_development_off_is_refused(tmp_path: Path) -> None:
    plain = FakeGit(tmp_path / "plain")
    commit(plain, plain.checkout, "README", "a project\n")
    plain.switch(plain.checkout, "wi/S-0001-a-slug")
    assert last_error(fgraph(["sync"], plain.checkout, plain)) == (
        2,
        [
            "fgraph: error: fgraph sync merges main into the branch of a work item:"
            " the development is off -- run fgraph config set development.enabled true"
        ],
    )


class TestAnUncommittedChange:
    @pytest.fixture
    def refused(self, moved: Path, repo: FakeGit, worktree: Path) -> Outcome:
        (worktree / "work.txt").write_text("changed\n", encoding="utf-8")
        return fgraph(["sync"], worktree, repo)

    def test_sync_is_refused_naming_the_file(self, refused: Outcome, worktree: Path) -> None:
        assert last_error(refused) == (
            2,
            [
                "fgraph: error: fgraph sync merges main into a work tree with nothing"
                f" uncommitted: {worktree} holds work.txt -- commit the Task's work,"
                " or block the Task first (fgraph block T-nnnn --reason TEXT"
                " --waiting-on TEXT), then sync"
            ],
        )

    def test_the_change_is_still_there(self, refused: Outcome, worktree: Path) -> None:
        text = (worktree / "work.txt").read_text(encoding="utf-8")
        assert (refused.status, refused.err.endswith("then sync\n"), text) == (
            2,
            True,
            "changed\n",
        )

    def test_a_refused_sync_leaves_the_stash_empty(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        for name, value in IDENTITY.items():
            monkeypatch.setenv(name, value)
        empty = tmp_path / "gitconfig"
        empty.touch()
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        path = tmp_path / "project"
        path.mkdir()
        git(path, "init", "--quiet", "--initial-branch", "main")
        record = path / ".fgraph"
        record.mkdir()
        (record / "config.toml").write_text("[development]\nenabled = true\n", encoding="utf-8")
        git(path, "add", ".fgraph/config.toml")
        git(path, "commit", "--quiet", "--message", "chore: turn the development on")
        for argv in (ADD_STORY, ADD_TASK, ["start", "S-0001"]):
            fgraph_on_git(argv, path)
        worktree = tmp_path / WORKTREE
        fgraph_on_git(["start", "T-0001"], worktree)
        (worktree / "work.txt").write_text("the work\n", encoding="utf-8")
        git(worktree, "add", "work.txt")
        git(worktree, "commit", "--quiet", "--message", "write work.txt")
        fgraph_on_git(ADD_OTHER, path)
        (path / "main.txt").write_text("main\n", encoding="utf-8")
        git(path, "add", "main.txt")
        git(path, "commit", "--quiet", "--message", "write main.txt")
        (worktree / "work.txt").write_text("changed\n", encoding="utf-8")
        fgraph_on_git(["sync"], worktree)
        assert git(worktree, "stash", "list") == ""


def test_a_branch_that_holds_main_already_says_so(
    moved: Path, repo: FakeGit, worktree: Path
) -> None:
    fgraph(["sync"], worktree, repo)
    again = fgraph(["sync"], worktree, repo)
    head = repo.head(worktree).sha[:7]
    assert (again.status, again.out) == (0, f"{BRANCH} holds main already at {head}\n")


def test_a_branch_that_holds_main_already_makes_no_commit(
    moved: Path, repo: FakeGit, worktree: Path
) -> None:
    fgraph(["sync"], worktree, repo)
    head = repo.head(worktree).sha
    again = fgraph(["sync"], worktree, repo)
    assert (again.status, repo.head(worktree).sha) == (0, head)


def test_an_untracked_file_does_not_stop_the_merge(
    moved: Path, repo: FakeGit, worktree: Path
) -> None:
    (worktree / "notes.txt").write_text("notes\n", encoding="utf-8")
    assert fgraph(["sync"], worktree, repo).status == 0


def test_an_untracked_file_stays_where_it_was(moved: Path, repo: FakeGit, worktree: Path) -> None:
    (worktree / "notes.txt").write_text("notes\n", encoding="utf-8")
    synced = fgraph(["sync"], worktree, repo)
    text = (worktree / "notes.txt").read_text(encoding="utf-8")
    assert (synced.status, text) == (0, "notes\n")
