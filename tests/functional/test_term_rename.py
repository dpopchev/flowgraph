"""The criterion of S-0242: fgraph amend OLD --name NEW renames a term, all about it following.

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
THING = ["add", "term", "thing", "--means", "a word another names"]
KIND = ["add", "term", "kind", "--means", "a kind of widget"]
STORY_ABOUT_WIDGET = ["add", "story", "the title", *CRITERION, "--about", "widget"]
LINE_ABOUT_WIDGET = ["note", "S-0001", "--finding", "x", "--about", "widget"]
RENAME = ["amend", "widget", "--name", "gadget"]
TASK = ["add", "task", "a task", "--parent", "S-0001", "--output", "o", "--check", "make"]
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
    """The checkout of main with a tracked record: widget, thing, kind, a Story and a line."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text(
        "[git]\ncommit = true\n[development]\nenabled = true\n", encoding="utf-8"
    )
    repo.commit_all(path, "first")
    for argv in (
        WIDGET,
        THING,
        KIND,
        ["relate", "widget", "is-a", "thing"],
        ["relate", "kind", "is-a", "widget"],
        STORY_ABOUT_WIDGET,
        LINE_ABOUT_WIDGET,
    ):
        assert fgraph(argv, path, repo).status == 0
    return path


class TestATermRenamed:
    @pytest.fixture
    def listed(self, checkout: Path, repo: FakeGit) -> str:
        return fgraph(["about", "widget"], checkout, repo).out

    @pytest.fixture
    def renamed(self, listed: str, checkout: Path, repo: FakeGit) -> Outcome:
        return fgraph(RENAME, checkout, repo)

    def test_exits_with_zero(self, renamed: Outcome) -> None:
        assert renamed.status == 0

    def test_says_the_term_is_renamed(self, renamed: Outcome) -> None:
        assert renamed.out == "renamed widget to gadget\n"

    def test_about_the_new_name_lists_what_about_the_old_one_listed(
        self, listed: str, renamed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert fgraph(["about", "gadget"], checkout, repo).out == listed.replace("widget", "gadget")

    def test_the_old_name_is_no_term(self, renamed: Outcome, checkout: Path, repo: FakeGit) -> None:
        assert fgraph(["show", "widget"], checkout, repo).status == 2

    def test_show_keeps_the_relations_the_item_and_the_line(
        self, renamed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "gadget"], checkout, repo).out
        assert ("is a  thing" in shown, "kinds  kind" in shown, "items  S-0001" in shown) == (
            True,
            True,
            True,
        )

    def test_the_commit_says_what_was_renamed(
        self, renamed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == "fgraph: rename term widget to gadget in the record"

    def test_the_commit_holds_every_file_changed(
        self, renamed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert sorted(repo.changed_files(repo.head(checkout).sha) or []) == [
            ".fgraph/items/S-0001.toml",
            ".fgraph/terms/gadget.toml",
            ".fgraph/terms/kind.toml",
            ".fgraph/terms/widget.toml",
        ]


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ["amend", "nothing", "--name", "gadget"],
            "fgraph: error: no term 'nothing' in the record",
        ),
        (
            ["amend", "widget", "--name", "thing"],
            "fgraph: error: the record holds the term 'thing' already",
        ),
        (
            ["amend", "widget", "--name", "Gadget"],
            "fgraph: error: 'Gadget' is no term name: lowercase words of letters and digits"
            " joined by -",
        ),
        (
            ["amend", "widget", "--name", "gadget", "--means", "x"],
            "fgraph: error: widget has no --means: --name renames a term alone",
        ),
        (
            ["amend", "widget", "--name", "gadget", "--title", "t"],
            "fgraph: error: widget has no --title: --name renames a term alone",
        ),
        (
            ["amend", "S-0001", "--name", "gadget"],
            "fgraph: error: S-0001 has no name: only a term is renamed by it",
        ),
    ],
    ids=["unknown", "held", "ill-spelled", "means", "title", "item"],
)
def test_a_refused_rename_exits_two_and_writes_nothing(
    checkout: Path, repo: FakeGit, argv: list[str], said: str
) -> None:
    head = repo.head(checkout).sha
    outcome = fgraph(argv, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == ((2, said), head)


@pytest.mark.parametrize(
    ("argv", "said"),
    [
        (
            ["amend", "gate", "--name", "gadget"],
            "fgraph: error: gate cannot be renamed: it is a term of the process",
        ),
        (
            ["amend", "widget", "--name", "gate"],
            "fgraph: error: gate cannot be renamed: it is a term of the process",
        ),
    ],
    ids=["old", "new"],
)
def test_a_term_of_the_process_old_or_new_is_refused(
    checkout: Path, repo: FakeGit, argv: list[str], said: str
) -> None:
    fgraph(["add", "term", "gate", "--means", "a check"], checkout, repo)
    assert last_error(fgraph(argv, checkout, repo)) == (2, said)


def test_a_started_item_about_the_term_refuses_the_rename(checkout: Path, repo: FakeGit) -> None:
    fgraph(TASK, checkout, repo)
    assert fgraph(["start", "S-0001"], checkout, repo).status == 0
    head = repo.head(checkout).sha
    outcome = fgraph(RENAME, checkout, repo)
    assert (last_error(outcome), repo.head(checkout).sha) == (
        (2, "fgraph: error: widget cannot be renamed: S-0001 is started and names it"),
        head,
    )


def test_a_branch_of_a_work_item_refuses_it(checkout: Path, repo: FakeGit, tmp_path: Path) -> None:
    fgraph(TASK, checkout, repo)
    assert fgraph(["start", "S-0001"], checkout, repo).status == 0
    outcome = fgraph(
        ["amend", "thing", "--name", "gizmo"],
        tmp_path / "project.worktrees" / "S-0001-the-title",
        repo,
    )
    assert last_error(outcome) == (
        2,
        f"fgraph: error: gizmo is not added here: the branch {BRANCH} writes S-0001 alone",
    )
