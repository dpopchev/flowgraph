"""The criterion of S-0216: fgraph remove NAME --reason TEXT takes out a term nothing names.

Run end to end through `run` on real files in a temporary directory and the fake of the port of
git, tests/functional/fake_git.py, from which its commit is read; no git process is started
(F-0047#1).
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Unpack

import pytest

from tests.functional.command import Effects, Outcome, fgraph_on_fake
from tests.functional.fake_git import FakeGit

pytestmark = pytest.mark.functional

NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
WIDGET = ["add", "term", "widget", "--means", "a word nothing uses"]
GADGET = ["add", "term", "gadget", "--means", "a word another names"]
STORY_ABOUT_WIDGET = ["add", "story", "the title", *CRITERION, "--about", "widget"]
LINE_ABOUT_WIDGET = ["note", "S-0001", "--finding", "x", "--about", "widget"]


def fgraph(argv: Sequence[str], cwd: Path, repo: FakeGit, **effects: Unpack[Effects]) -> Outcome:
    """Run the command in cwd on the repository of the test, given those effects."""
    return fgraph_on_fake(argv, cwd, repo, **effects)


@pytest.fixture
def repo(tmp_path: Path) -> FakeGit:
    """The repository of the test, its checkout of main at tmp_path / "project"."""
    return FakeGit(tmp_path / "project")


def term_file(cwd: Path, name: str) -> Path:
    """The file of the term name in the record of cwd."""
    return cwd / ".fgraph" / "terms" / f"{name}.toml"


@pytest.fixture
def checkout(repo: FakeGit) -> Path:
    """The checkout of main with one commit, whose record is tracked."""
    path = repo.checkout
    (path / ".fgraph").mkdir(parents=True)
    (path / ".fgraph" / "config.toml").write_text("[git]\ncommit = true\n", encoding="utf-8")
    repo.commit_all(path, "first")
    return path


class TestATermNothingNamesRemoved:
    @pytest.fixture
    def removed(self, checkout: Path, repo: FakeGit) -> Outcome:
        fgraph(WIDGET, checkout, repo)
        return fgraph(["remove", "widget", "--reason", "gone"], checkout, repo)

    def test_exits_with_zero(self, removed: Outcome) -> None:
        assert removed.status == 0

    def test_says_the_term_is_removed(self, removed: Outcome) -> None:
        assert removed.out == "removed widget\n"

    def test_terms_no_longer_lists_it(
        self, removed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert "widget" not in fgraph(["terms"], checkout, repo).out

    def test_show_is_refused_as_no_term_of_the_record(
        self, removed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        shown = fgraph(["show", "widget"], checkout, repo)
        assert (shown.status, shown.err.splitlines()[-1]) == (
            2,
            "fgraph: error: no term 'widget' in the record",
        )

    def test_its_file_is_gone(self, removed: Outcome, checkout: Path) -> None:
        assert not term_file(checkout, "widget").exists()

    def test_the_commit_says_what_was_removed(
        self, removed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        assert repo.head(checkout).message == "fgraph: remove term widget: gone in the record"

    def test_the_commit_holds_only_the_deletion_of_the_file_of_the_term(
        self, removed: Outcome, checkout: Path, repo: FakeGit
    ) -> None:
        files = repo.changed_files(repo.head(checkout).sha)
        assert (files, ".fgraph/terms/widget.toml" in repo.head(checkout).tree) == (
            [".fgraph/terms/widget.toml"],
            False,
        )


def named_by_an_item(cwd: Path, repo: FakeGit) -> None:
    fgraph(WIDGET, cwd, repo)
    fgraph(STORY_ABOUT_WIDGET, cwd, repo)


def named_by_a_line(cwd: Path, repo: FakeGit) -> None:
    fgraph(WIDGET, cwd, repo)
    fgraph(GADGET, cwd, repo)
    fgraph(["add", "story", "the title", *CRITERION, "--about", "gadget"], cwd, repo)
    fgraph(LINE_ABOUT_WIDGET, cwd, repo)


def named_by_a_part(cwd: Path, repo: FakeGit) -> None:
    fgraph(WIDGET, cwd, repo)
    fgraph(GADGET, cwd, repo)
    fgraph(["relate", "widget", "part-of", "gadget"], cwd, repo)


def named_by_a_kind(cwd: Path, repo: FakeGit) -> None:
    fgraph(WIDGET, cwd, repo)
    fgraph(GADGET, cwd, repo)
    fgraph(["relate", "widget", "is-a", "gadget"], cwd, repo)


def of_the_process(cwd: Path, repo: FakeGit) -> None:
    fgraph(["add", "term", "story", "--means", "a work item"], cwd, repo)


@pytest.mark.parametrize(
    ("setup", "argv", "name", "said"),
    [
        (
            named_by_an_item,
            ["remove", "widget", "--reason", "gone"],
            "widget",
            "widget cannot be removed: S-0001 is about it",
        ),
        (
            named_by_a_line,
            ["remove", "widget", "--reason", "gone"],
            "widget",
            "widget cannot be removed: a knowledge line of S-0001 is about it",
        ),
        (
            named_by_a_part,
            ["remove", "gadget", "--reason", "gone"],
            "gadget",
            "gadget cannot be removed: widget is part-of it",
        ),
        (
            named_by_a_kind,
            ["remove", "gadget", "--reason", "gone"],
            "gadget",
            "gadget cannot be removed: widget is-a it",
        ),
        (
            of_the_process,
            ["remove", "story", "--reason", "gone"],
            "story",
            "story cannot be removed: it is a term of the process",
        ),
        (
            named_by_an_item,
            ["remove", "widget", "--superseded-by", "S-0001"],
            "widget",
            "widget is a term: it is removed with --reason alone",
        ),
        (
            named_by_an_item,
            ["remove", "widget"],
            "widget",
            "a remove takes --reason or --superseded-by, or both",
        ),
    ],
    ids=["item", "line", "part-of", "is-a", "process", "superseded-by", "no-reason"],
)
def test_a_term_refused_exits_with_two_says_why_and_keeps_its_file(
    setup: object, argv: list[str], name: str, said: str, tmp_path: Path, repo: FakeGit
) -> None:
    assert callable(setup)
    setup(tmp_path, repo)
    refused = fgraph(argv, tmp_path, repo)
    assert (
        refused.status,
        refused.err.splitlines()[-1],
        term_file(tmp_path, name).exists(),
    ) == (2, f"fgraph: error: {said}", True)
