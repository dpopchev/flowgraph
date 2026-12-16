"""The criterion of S-0334, its fourth invariant: a commit outside the record is refused by name.

A commit of main its remote lacks that changes a file outside the record folder is refused, exit
2, before anything is pushed and before the tracker is opened; a merge made by the catch-up
changes no file of its own and is carried. Run on the fakes of git and of the tracker.
"""

from pathlib import Path

import pytest

from flowgraph.cli import read_config
from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit
from tests.tracker.pushed import MAPPING, FakeTracker, token_line

pytestmark = pytest.mark.functional

PULL_REQUEST = '[delivery]\nmain = "pull-request"\n'
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
RECORD_PUSH = ["record", "push"]
URL = "https://dev.azure.com/org/Proj/_git/project/pullrequest/1"
REFUSED = (
    "fgraph record push carries the commits of the record alone: {short} {subject} changes"
    " {paths} -- nothing is pushed and no record-pull-request is opened"
)


def run(argv: list[str], cwd: Path, repo: FakeGit, tracker: FakeTracker) -> Outcome:
    """Run the command in cwd on the fake git and the fake tracker, the record found by the key
    fgraph.record when the repository sets it."""
    return fgraph_on_fake(
        argv,
        cwd,
        repo,
        record=False,
        load_config=read_config,
        open_tracker=tracker.open,
        find_named=repo.find_named,
    )


def configured(tmp_path: Path, repo: FakeGit, folder: str = ".fgraph") -> Path:
    """The checkout of main, its record in the folder, the configuration committed and on the
    origin, main tracking it, every push of main refused by the remote."""
    checkout = repo.checkout
    config = checkout / folder / "config.toml"
    config.parent.mkdir()
    config.write_text(f"{PULL_REQUEST}{MAPPING}{token_line(tmp_path)}", encoding="utf-8")
    repo.commit_all(checkout, "chore: set the configuration")
    repo.track("main")
    repo.refused_pushes.add("main")
    return checkout


def add_story(checkout: Path, repo: FakeGit, tracker: FakeTracker, title: str) -> None:
    """Add a Story, which fgraph commits on main as a commit of the record."""
    run(["add", "story", title, *CRITERION], checkout, repo, tracker)


def outside(checkout: Path, repo: FakeGit, *names: str) -> str:
    """Commit files of those names beside the record on main; the sha of the commit."""
    for name in names:
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text(f"{name}\n", encoding="utf-8")
    return repo.commit_all(checkout, "feat: write the source", *names)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at project."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def tracker(repo: FakeGit) -> FakeTracker:
    """The fake tracker, which merges a pull request on the origin when it is completed."""
    return FakeTracker(merges=lambda asked: repo.merge_on_origin(asked.source, "Merge pr 1"))


class TestACommitOutsideTheRecord:
    @pytest.fixture
    def refused(
        self, tmp_path: Path, repo: FakeGit, tracker: FakeTracker
    ) -> tuple[Outcome, str, str]:
        checkout = configured(tmp_path, repo)
        add_story(checkout, repo, tracker, "Story 0")
        sha = outside(checkout, repo, "src/app.py")
        add_story(checkout, repo, tracker, "Story 1")
        before = repo.heads["main"]
        return run(RECORD_PUSH, checkout, repo, tracker), sha, before

    def test_it_exits_with_two_naming_the_commit_its_subject_and_the_file(
        self, refused: tuple[Outcome, str, str]
    ) -> None:
        outcome, sha, _ = refused
        line = REFUSED.format(short=sha[:7], subject="feat: write the source", paths="src/app.py")
        assert (outcome.status, outcome.out, outcome.err.splitlines()[-1]) == (
            2,
            "",
            f"fgraph: error: {line}",
        )

    def test_nothing_is_pushed_and_main_is_not_moved(
        self, refused: tuple[Outcome, str, str], repo: FakeGit
    ) -> None:
        assert (repo.pushes, repo.heads["main"]) == ([], refused[2])

    def test_no_tracker_is_opened(
        self, refused: tuple[Outcome, str, str], tracker: FakeTracker
    ) -> None:
        assert (tracker.opened, tracker.asked) == ([], [])


def test_each_commit_outside_the_record_is_named_on_a_line_of_its_own(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = configured(tmp_path, repo)
    first = outside(checkout, repo, "src/one.py")
    second = outside(checkout, repo, "docs/two.md", "src/three.py")
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    subject = "feat: write the source"
    assert outcome.err.splitlines()[-2:] == [
        "fgraph: error: "
        + REFUSED.format(short=second[:7], subject=subject, paths="docs/two.md, src/three.py"),
        REFUSED.format(short=first[:7], subject=subject, paths="src/one.py"),
    ]


def test_a_merge_made_by_the_catch_up_is_carried(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    checkout = configured(tmp_path, repo)
    repo.commit_on_origin("src/theirs.py", "theirs\n", "feat: their source")
    add_story(checkout, repo, tracker, "Story 0")
    repo.catch_up(checkout, "main")
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    merge = repo.remote().heads["main"][:7]
    line = f"carried 2 commits of the record to main by its record-pull-request {URL} at {merge}\n"
    assert outcome == Outcome(0, line, "")


def test_a_record_in_the_folder_git_config_fgraph_record_names_is_carried(
    tmp_path: Path, repo: FakeGit, tracker: FakeTracker
) -> None:
    repo.config["fgraph.record"] = "plan"
    checkout = configured(tmp_path, repo, "plan")
    add_story(checkout, repo, tracker, "Story 0")
    outcome = run(RECORD_PUSH, checkout, repo, tracker)
    merge = repo.remote().heads["main"][:7]
    line = f"carried 1 commit of the record to main by its record-pull-request {URL} at {merge}\n"
    assert outcome == Outcome(0, line, "")
