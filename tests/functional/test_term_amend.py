"""The criterion of S-0229: fgraph amend TERM --means TEXT changes the meaning of a term in place.

Run end to end through `run` on real files in a temporary directory and the fake of the port of
git, tests/functional/fake_git.py, from which its commit is read; no git process is started
(F-0047#1).
"""

from collections.abc import Sequence
from pathlib import Path

import pytest

from tests.functional.command import Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
WIDGET = ["add", "term", "widget", "--means", "a word"]
GADGET = ["add", "term", "gadget", "--means", "a word another names"]
STORY_ABOUT_WIDGET = ["add", "story", "the title", *CRITERION, "--about", "widget"]
LINE_ABOUT_WIDGET = ["note", "S-0001", "--finding", "x", "--about", "widget"]
AMEND = ["amend", "widget", "--means", "a new word"]
BRANCH = "wi/S-0001-the-title"


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit) -> Outcome:
    """Run the command in cwd on the repository of the test."""
    return fgraph_on_fake(argv, cwd, repo)


def last_error(outcome: Outcome) -> tuple[int, str]:
    """The exit status of a run and the last line of its error output."""
    return outcome.status, outcome.err.splitlines()[-1]


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with one commit, whose record is tracked and holds widget."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(
        "[git]\ncommit = true\n[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "first")
    for argv in (WIDGET, GADGET, ["relate", "widget", "is-a", "gadget"]):
        fgraph(argv, path, repo)
    fgraph(STORY_ABOUT_WIDGET, path, repo)
    fgraph(LINE_ABOUT_WIDGET, path, repo)
    return path


class TestTheMeaningOfATermAmended:
    @pytest.fixture
    def amended(self, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(AMEND, checkout, repo)

    def test_exits_with_zero(self, amended: Outcome) -> None:
        assert amended.status == 0

    def test_says_the_term_is_amended(self, amended: Outcome) -> None:
        assert amended.out == "amended widget\n"

    def test_terms_lists_the_new_meaning(
        self, amended: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert "  widget  a new word\n" in fgraph(["terms"], checkout, repo).out

    def test_show_keeps_the_relation_the_item_and_the_line(
        self, amended: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "widget"], checkout, repo).out
        assert ("is a  gadget" in shown, "items  S-0001" in shown, "S-0001  finding" in shown) == (
            True,
            True,
            True,
        )

    def test_the_commit_says_what_was_amended(
        self, amended: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == "fgraph: amend term widget in the record"

    def test_the_commit_holds_the_file_of_the_term_alone(
        self, amended: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.changed_files(repo.head(checkout).sha) == [".fgraph/terms/widget.toml"]

    def test_no_decision_line_is_written(
        self, amended: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert "decision" not in fgraph(["show", "S-0001"], checkout, repo).out


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (["amend", "gate", "--means", "x"], "fgraph: error: no term 'gate' in the record"),
        (["amend", "widget"], "fgraph: error: amend rewrites no part of widget: name one"),
        (["amend", "widget", "--means", " "], "fgraph: error: meaning is empty"),
        (
            ["amend", "widget", "--means", "x", "--title", "t"],
            "fgraph: error: widget has no --title: only --means amends a term",
        ),
        (
            ["amend", "S-0001", "--means", "x"],
            "fgraph: error: S-0001 has no means: only a term is amended by it",
        ),
    ],
    ids=["unknown", "no-means", "blank", "beside", "item"],
)
def test_a_refused_amend_exits_two_and_writes_nothing(
    checkout: Path, repo: FakeGit, argv: list[str], said: str
) -> None:
    head = repo.head(checkout).sha
    outcome = fgraph(argv, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == ((2, said), head)


def test_a_term_of_the_process_is_refused(checkout: Path, repo: FakeGit) -> None:
    fgraph(["add", "term", "gate", "--means", "a check"], checkout, repo)
    outcome = fgraph(["amend", "gate", "--means", "x"], checkout, repo)
    assert last_error(outcome) == (
        2,
        "fgraph: error: gate cannot be amended: it is a term of the process",
    )


def test_a_branch_of_a_work_item_refuses_it(checkout: Path, repo: FakeGit, tmp_path: Path) -> None:
    task = ["add", "task", "a task", "--parent", "S-0001", "--output", "o", "--check", "make"]
    fgraph(task, checkout, repo)
    started = fgraph(["start", "S-0001"], checkout, repo)
    assert started.status == 0, started.err
    outcome = fgraph(AMEND, tmp_path / "project.worktrees" / "S-0001-the-title", repo)
    assert last_error(outcome) == (
        2,
        f"fgraph: error: widget is not amended here: the branch {BRANCH} writes S-0001 alone",
    )
