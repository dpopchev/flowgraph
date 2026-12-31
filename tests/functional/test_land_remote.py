"""The criterion of S-0342: a landing through a pull request cuts the branch it published.

Once the work item is completed and its local branch removed, the branch on the origin is deleted
where it is at the last commit of the source branch of the merged pull request, or where main
holds it; else it is left and a line says why. Run end to end on the fakes of git and of the
tracker, then on the function that decides, on the fake and on real git, since this code deletes.
"""

import subprocess
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from flowgraph.command import land_remote
from flowgraph.development.commit import Said, WorkTree, open_git
from flowgraph.development.git_command import GitError
from flowgraph.development.pull_git import push_beside
from flowgraph.development.way import MergeCommit, PullRequest
from flowgraph.tracker.port import Completed
from tests.functional.command import Outcome
from tests.functional.fake_git import FakeGit
from tests.tracker.landing import (
    BRANCH,
    LAND,
    UNCHECKED_WARNING,
    URL,
    WORKTREE,
    fgraph,
    pushed,
)
from tests.tracker.pushed import FakeTracker

LANDED = "run: an action -> another\n"
DELETED = f"deleted {BRANCH} from origin\n"
HOLDS = f"left {BRANCH} on origin: it holds a commit main lacks\n"
MOVED = f"left {BRANCH} on origin: it moved while it was read\n"
ITEM = "S-0001"
OTHERS = ["main", "fgraph/record", "wi/S-0002-another-item", "wi/S-0001"]


@dataclass(frozen=True)
class Opened:
    """The checkout whose pull request is opened, and the commit its branch is at on the origin."""

    path: Path
    tip: str


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker() -> FakeTracker:
    """The fake tracker the record is pushed to."""
    return FakeTracker()


@pytest.fixture
def opened(tmp_path: Path, repo: FakeGit, tracker: FakeTracker) -> Opened:
    """The checkout once its pull request is opened and its branch published."""
    path = pushed(tmp_path, repo, tracker)
    fgraph(LAND, path, repo, tracker)
    return Opened(path, repo.remote().heads[BRANCH])


def land(opened: Opened, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """The landing run again once the pull request is merged."""
    return fgraph(LAND, opened.path, repo, tracker)


def merged(repo: FakeGit, tracker: FakeTracker, source: str = "") -> None:
    """The host merges the pull request with a merge commit; its source commit as it says."""
    tracker.pulls[0] = Completed(URL, repo.merge_on_origin(BRANCH, "Merge pull request 1"), source)


def squashed(repo: FakeGit, tracker: FakeTracker, source: str) -> None:
    """The host squashes the pull request into one commit that holds no commit of the branch."""
    tracker.pulls[0] = Completed(URL, repo.squash_on_origin(BRANCH, "feat: squashed"), source)


def pushed_after(repo: FakeGit) -> str:
    """A commit pushed to the branch on the origin after the merge, which main lacks; its sha."""
    main = repo.remote().heads["main"]
    late = repo.commit_on_origin("late.txt", "a late change\n", "feat: a late change")
    repo.remote().heads[BRANCH] = late
    repo.remote().heads["main"] = main
    return late


@pytest.mark.functional
class TestALandingThroughAPullRequest:
    def test_land_says_it_deleted_the_branch_from_the_origin(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        at = repo.remote().heads["main"][:7]
        expected = Outcome(0, f"landed {ITEM} at {at}\n{LANDED}{DELETED}", UNCHECKED_WARNING)
        assert land(opened, repo, tracker) == expected

    def test_the_origin_holds_no_branch_of_the_work_item_then(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        land(opened, repo, tracker)
        assert BRANCH not in repo.remote().heads

    def test_the_local_branch_and_its_worktree_are_removed_too(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker, tmp_path: Path
    ) -> None:
        merged(repo, tracker)
        land(opened, repo, tracker)
        assert (BRANCH in repo.heads, (tmp_path / WORKTREE).exists()) == (False, False)

    def test_a_squash_of_the_host_deletes_the_branch_at_its_source_commit(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        squashed(repo, tracker, opened.tip)
        land(opened, repo, tracker)
        assert BRANCH not in repo.remote().heads

    def test_a_squash_of_the_host_says_it_deleted_the_branch(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        squashed(repo, tracker, opened.tip)
        assert DELETED in land(opened, repo, tracker).out

    def test_a_squash_with_no_source_commit_known_leaves_the_branch(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        squashed(repo, tracker, "")
        land(opened, repo, tracker)
        assert repo.remote().heads[BRANCH] == opened.tip

    def test_a_squash_with_no_source_commit_known_says_it_holds_a_commit_main_lacks(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        squashed(repo, tracker, "")
        outcome = land(opened, repo, tracker)
        assert (outcome.status, outcome.out.endswith(f"{LANDED}{HOLDS}")) == (0, True)

    def test_a_squash_whose_source_commit_is_another_leaves_the_branch(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        squashed(repo, tracker, "f" * 40)
        land(opened, repo, tracker)
        assert repo.remote().heads[BRANCH] == opened.tip

    def test_a_branch_pushed_to_after_the_merge_stays_with_its_new_commit(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker, opened.tip)
        late = pushed_after(repo)
        land(opened, repo, tracker)
        assert repo.remote().heads[BRANCH] == late

    def test_a_branch_pushed_to_after_the_merge_is_said_to_hold_a_commit_main_lacks(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker, opened.tip)
        pushed_after(repo)
        outcome = land(opened, repo, tracker)
        assert (outcome.status, outcome.out.endswith(f"{LANDED}{HOLDS}")) == (0, True)

    def test_a_branch_the_host_deleted_at_the_merge_is_no_error_and_says_nothing(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        del repo.remote().heads[BRANCH]
        at = repo.remote().heads["main"][:7]
        expected = Outcome(0, f"landed {ITEM} at {at}\n{LANDED}", UNCHECKED_WARNING)
        assert land(opened, repo, tracker) == expected

    def test_a_deletion_the_remote_refuses_leaves_the_landing_whole_with_its_status(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        repo.refused_pushes.add(BRANCH)
        outcome = land(opened, repo, tracker)
        refusals = outcome.err.removeprefix(UNCHECKED_WARNING)
        assert (outcome.status, outcome.out.startswith("landed"), refusals.count("\n")) == (
            0,
            True,
            1,
        )

    def test_a_deletion_the_remote_refuses_names_the_push_that_deletes_the_branch(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        repo.refused_pushes.add(BRANCH)
        lease = f"--force-with-lease=refs/heads/{BRANCH}:{opened.tip}"
        push = f"git push origin {lease} :refs/heads/{BRANCH}\n"
        assert land(opened, repo, tracker).err.endswith(push)

    def test_a_deletion_the_remote_refuses_leaves_the_branch_with_its_commit(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        repo.refused_pushes.add(BRANCH)
        land(opened, repo, tracker)
        assert repo.remote().heads[BRANCH] == opened.tip

    def test_the_work_item_is_completed_whatever_became_of_the_branch(
        self, opened: Opened, repo: FakeGit, tracker: FakeTracker
    ) -> None:
        merged(repo, tracker)
        repo.refused_pushes.add(BRANCH)
        land(opened, repo, tracker)
        status = fgraph(["status"], opened.path, repo, tracker).out
        assert f"  {ITEM}  " in status.split("completed")[-1]


@dataclass
class Origin:
    """A repository whose origin holds main, the branch of the work item, that of the record and
    that of another work item, each at the commit main is on, and the steps asked of its git."""

    repo: FakeGit
    tip: str
    deleted: list[str]
    reads: list[str]

    def work_tree(self, **steps: Callable[..., object]) -> WorkTree:
        """The work tree of the repository, its landing steps replaced by those given."""
        found = self.repo.open_git(self.repo.checkout)
        assert found is not None
        return replace(found, landing=replace(found.landing, **steps))

    def spies(self) -> dict[str, Callable[..., object]]:
        """The two steps of the origin, each noting the branch it was asked."""
        read, delete = self.repo.remote_tip, self.repo.delete_remote

        def remote_tip(branch: str, beside: str) -> str | None:
            self.reads.append(branch)
            return read(branch, beside)

        def delete_remote(branch: str, beside: str, tip: str) -> str:
            self.deleted.append(branch)
            return delete(branch, beside, tip)

        return {"remote_tip": remote_tip, "delete_remote": delete_remote}

    def cut(self, name: str = BRANCH, pull: Completed | None = None) -> Said:
        """What `cut` says of the branch of this name for the pull request."""
        return land_remote.cut(PullRequest(), ITEM, name, pull, self.work_tree(**self.spies()))

    def cut_with(self, **steps: Callable[..., object]) -> Said:
        """What `cut` says of the branch of the work item, the steps given in place of the fake."""
        return land_remote.cut(PullRequest(), ITEM, BRANCH, None, self.work_tree(**steps))

    def late(self) -> str:
        """A commit on the origin that main lacks, the branch there moved to it; its sha."""
        late = self.repo.commit_on_origin("late.txt", "x\n", "feat: late")
        self.repo.remote().heads[BRANCH] = late
        self.repo.remote().heads["main"] = self.tip
        return late


@pytest.fixture
def origin(tmp_path: Path) -> Origin:
    """The origin holds main and the three branches, each at the commit main is on."""
    repo = FakeGit(tmp_path / "project")
    tip = repo.commit_all(repo.checkout, "feat: the work")
    repo.track("main")
    for name in (BRANCH, "fgraph/record", "wi/S-0002-another-item", "wi/S-0001"):
        repo.remote().heads[name] = tip
    return Origin(repo, tip, [], [])


@pytest.mark.functional
class TestWhatBecomesOfTheBranch:
    def test_a_branch_main_holds_is_deleted_and_said_so(self, origin: Origin) -> None:
        assert origin.cut() == Said(DELETED)

    def test_a_branch_main_holds_is_gone_from_the_origin(self, origin: Origin) -> None:
        origin.cut()
        assert BRANCH not in origin.repo.remote().heads

    @pytest.mark.parametrize("name", OTHERS)
    def test_a_name_that_is_not_the_branch_of_this_work_item_is_never_deleted(
        self, origin: Origin, name: str
    ) -> None:
        before = dict(origin.repo.remote().heads)
        origin.cut(name)
        assert (origin.repo.remote().heads, origin.deleted) == (before, [])

    @pytest.mark.parametrize("name", OTHERS)
    def test_a_name_that_is_not_the_branch_of_this_work_item_reads_nothing_and_says_nothing(
        self, origin: Origin, name: str
    ) -> None:
        assert (origin.cut(name), origin.reads) == (Said(""), [])

    def test_a_way_that_is_no_pull_request_reads_nothing_and_deletes_nothing(
        self, origin: Origin
    ) -> None:
        work_tree = origin.work_tree(**origin.spies())
        said = land_remote.cut(MergeCommit("a message"), ITEM, BRANCH, None, work_tree)
        assert (said, origin.reads, origin.deleted) == (Said(""), [], [])

    def test_a_branch_the_remote_lacks_says_nothing_and_deletes_nothing(
        self, origin: Origin
    ) -> None:
        del origin.repo.remote().heads[BRANCH]
        assert (origin.cut(), origin.deleted) == (Said(""), [])

    def test_a_branch_holding_a_commit_main_lacks_is_left_with_one_line(
        self, origin: Origin
    ) -> None:
        origin.late()
        assert (origin.cut(), origin.deleted) == (Said(HOLDS), [])

    def test_a_branch_at_the_source_commit_is_deleted_though_main_lacks_it(
        self, origin: Origin
    ) -> None:
        late = origin.late()
        assert origin.cut(pull=Completed(URL, late, late)) == Said(DELETED)

    def test_a_branch_that_moves_between_the_read_and_the_push_stays_with_its_new_commit(
        self, origin: Origin
    ) -> None:
        late = origin.repo.commit_on_origin("late.txt", "x\n", "feat: late")
        origin.repo.remote().heads["main"] = origin.tip
        read = origin.repo.remote_tip

        def moves_after_the_read(branch: str, beside: str) -> str | None:
            found = read(branch, beside)
            origin.repo.remote().heads[BRANCH] = late
            return found

        origin.cut_with(remote_tip=moves_after_the_read)
        assert origin.repo.remote().heads[BRANCH] == late

    def test_a_branch_that_moves_between_the_read_and_the_push_is_said_to_have_moved(
        self, origin: Origin
    ) -> None:
        late = origin.repo.commit_on_origin("late.txt", "x\n", "feat: late")
        origin.repo.remote().heads["main"] = origin.tip
        read = origin.repo.remote_tip

        def moves_after_the_first_read(branch: str, beside: str) -> str | None:
            found = read(branch, beside)
            origin.repo.remote().heads[BRANCH] = late
            return found

        assert origin.cut_with(remote_tip=moves_after_the_first_read) == Said(MOVED)

    def test_a_read_that_fails_deletes_nothing(self, origin: Origin) -> None:
        def unreachable(branch: str, beside: str) -> str | None:
            raise GitError("git ls-remote origin failed: no route")

        spies = origin.spies() | {"remote_tip": unreachable}
        land_remote.cut(PullRequest(), ITEM, BRANCH, None, origin.work_tree(**spies))
        assert (origin.deleted, BRANCH in origin.repo.remote().heads) == ([], True)

    def test_a_read_that_fails_is_a_warning_and_no_raise(self, origin: Origin) -> None:
        def unreachable(branch: str, beside: str) -> str | None:
            raise GitError("git ls-remote origin failed: no route")

        refused = "git ls-remote origin failed: no route"
        expected = Said("", f"fgraph: warning: {refused} -- {BRANCH} is not deleted from origin\n")
        assert origin.cut_with(remote_tip=unreachable) == expected

    def test_a_main_that_tracks_nothing_is_a_warning_and_no_raise(self, tmp_path: Path) -> None:
        alone = FakeGit(tmp_path / "project")
        work_tree = alone.open_git(alone.checkout)
        assert work_tree is not None
        said = land_remote.cut(PullRequest(), ITEM, BRANCH, None, work_tree)
        assert said.warning == (
            "fgraph: warning: main tracks no branch of a remote to push to"
            f" -- {BRANCH} is not deleted from the remote\n"
        )

    def test_a_deletion_refused_names_the_push_that_deletes_the_branch_at_that_commit_alone(
        self, origin: Origin
    ) -> None:
        origin.repo.refused_pushes.add(BRANCH)
        by_hand = (
            f"{BRANCH} stays on origin, delete it with: git push origin"
            f" --force-with-lease=refs/heads/{BRANCH}:{origin.tip} :refs/heads/{BRANCH}\n"
        )
        assert origin.cut().warning.endswith(by_hand)

    def test_a_deletion_refused_leaves_the_branch_and_says_nothing_on_the_output(
        self, origin: Origin
    ) -> None:
        origin.repo.refused_pushes.add(BRANCH)
        said = origin.cut()
        assert (said.out, said.status, BRANCH in origin.repo.remote().heads) == ("", 0, True)

    def test_a_deletion_refused_for_a_branch_gone_meanwhile_says_nothing(
        self, origin: Origin
    ) -> None:
        gone = origin.repo.delete_remote

        def gone_first(branch: str, beside: str, tip: str) -> str:
            del origin.repo.remote().heads[branch]
            return gone(branch, beside, tip)

        assert origin.cut_with(delete_remote=gone_first) == Said("")


IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def commit(cwd: Path, name: str) -> None:
    """Commit a file of that name in cwd."""
    (cwd / name).write_text(f"{name}\n", encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "--quiet", "--message", f"write {name}")


@dataclass(frozen=True)
class Real:
    """A checkout of main whose pull request was merged on a bare origin by a merge commit, the
    branch of the work item published and removed locally; the origin and a clone beside it."""

    checkout: Path
    origin: Path
    other: Path

    def cut(self) -> Said:
        """What `cut` says of the branch for the pull request, on the real git of the checkout."""
        work_tree = open_git(self.checkout)
        assert work_tree is not None
        return land_remote.cut(PullRequest(), ITEM, BRANCH, None, work_tree)

    def push_late(self) -> str:
        """A commit pushed to the branch on the origin from the clone; its sha."""
        git(self.other, "switch", "--quiet", "--detach", f"origin/{BRANCH}")
        commit(self.other, "late.txt")
        git(self.other, "push", "--quiet", "origin", f"HEAD:refs/heads/{BRANCH}")
        return git(self.other, "rev-parse", "HEAD")

    def tip(self) -> str:
        """The sha of the branch on the origin, empty when it holds none."""
        listed = git(self.origin, "for-each-ref", "--format=%(objectname)", f"refs/heads/{BRANCH}")
        return listed


@pytest.fixture
def real(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Real:
    """The checkout with main caught up with the merge of the host, in a folder of the test."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    config = tmp_path / "gitconfig"
    config.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    origin, project, other = (tmp_path / name for name in ("origin.git", "project", "other"))
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(origin))
    project.mkdir()
    git(project, "init", "--quiet", "--initial-branch", "main")
    commit(project, "README")
    git(project, "remote", "add", "origin", str(origin))
    git(project, "push", "--quiet", "--set-upstream", "origin", "main")
    git(project, "switch", "--quiet", "--create", BRANCH)
    commit(project, "work.txt")
    git(project, "switch", "--quiet", "main")
    push_beside(project, BRANCH, "main")
    git(tmp_path, "clone", "--quiet", str(origin), str(other))
    git(other, "merge", "--quiet", "--no-ff", "--message", "Merge pull request", f"origin/{BRANCH}")
    git(other, "push", "--quiet", "origin", "main")
    git(project, "pull", "--quiet", "--no-rebase")
    git(project, "branch", "--quiet", "--delete", "--force", BRANCH)
    return Real(project, origin, other)


@pytest.mark.edge
class TestOnRealGit:
    def test_a_branch_main_holds_is_deleted_and_said_so(self, real: Real) -> None:
        assert real.cut() == Said(DELETED)

    def test_a_branch_main_holds_is_gone_from_the_origin(self, real: Real) -> None:
        real.cut()
        assert real.tip() == ""

    def test_a_branch_pushed_to_after_the_merge_stays_with_its_new_commit(self, real: Real) -> None:
        late = real.push_late()
        real.cut()
        assert real.tip() == late

    def test_a_branch_pushed_to_after_the_merge_is_said_to_hold_a_commit_main_lacks(
        self, real: Real
    ) -> None:
        real.push_late()
        assert real.cut() == Said(HOLDS)
