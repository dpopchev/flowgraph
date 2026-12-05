"""The criterion of S-0216: fgraph remove NAME --reason TEXT takes out a term nothing names.

Run end to end through `run` on real files in a temporary directory; its commit is read from a
real git repository, whose identity comes from the environment and no git config is read.
"""

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from flowgraph.cli import open_files, open_git, read_config, run

pytestmark = pytest.mark.functional

XFAIL = pytest.mark.xfail(strict=True, reason="S-0216: fgraph remove takes no term")
NOW = datetime(2026, 1, 1, tzinfo=UTC)
CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
WIDGET = ["add", "term", "widget", "--means", "a word nothing uses"]
GADGET = ["add", "term", "gadget", "--means", "a word another names"]
STORY_ABOUT_WIDGET = ["add", "story", "the title", *CRITERION, "--about", "widget"]
LINE_ABOUT_WIDGET = ["note", "S-0001", "--finding", "x", "--about", "widget"]


@dataclass(frozen=True)
class Outcome:
    """What one run of the command left: its exit status, its output and its error output."""

    status: int
    out: str
    err: str


def fgraph(argv: Sequence[str], cwd: Path) -> Outcome:
    """Run the command in cwd, whose record is `.fgraph/`, on its files and the real git."""
    (cwd / ".fgraph").mkdir(exist_ok=True)
    out: list[str] = []
    err: list[str] = []
    status = run(
        argv,
        cwd,
        Path.is_dir,
        out.append,
        err.append,
        open_store=open_files,
        now=lambda: NOW,
        open_git=open_git,
        load_config=read_config,
    )
    return Outcome(status, "".join(out), "".join(err))


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails the test on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def term_file(cwd: Path, name: str) -> Path:
    """The file of the term name in the record of cwd."""
    return cwd / ".fgraph" / "terms" / f"{name}.toml"


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with one commit, whose record is tracked."""
    path = tmp_path / "project"
    (path / ".fgraph").mkdir(parents=True)
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / ".fgraph" / "config.toml").write_text("[git]\ncommit = true\n", encoding="utf-8")
    git(path, "add", ".fgraph/config.toml")
    git(path, "commit", "--quiet", "--message", "first")
    return path


class TestATermNothingNamesRemoved:
    @pytest.fixture
    def removed(self, checkout: Path) -> Outcome:
        fgraph(WIDGET, checkout)
        return fgraph(["remove", "widget", "--reason", "gone"], checkout)

    @XFAIL
    def test_exits_with_zero(self, removed: Outcome) -> None:
        assert removed.status == 0

    @XFAIL
    def test_says_the_term_is_removed(self, removed: Outcome) -> None:
        assert removed.out == "removed widget\n"

    @XFAIL
    def test_terms_no_longer_lists_it(self, removed: Outcome, checkout: Path) -> None:
        assert "widget" not in fgraph(["terms"], checkout).out

    @XFAIL
    def test_show_is_refused_as_no_term_of_the_record(
        self, removed: Outcome, checkout: Path
    ) -> None:
        shown = fgraph(["show", "widget"], checkout)
        assert (shown.status, shown.err.splitlines()[-1]) == (
            2,
            "fgraph: error: no term 'widget' in the record",
        )

    @XFAIL
    def test_its_file_is_gone(self, removed: Outcome, checkout: Path) -> None:
        assert not term_file(checkout, "widget").exists()

    @XFAIL
    def test_the_commit_says_what_was_removed(self, removed: Outcome, checkout: Path) -> None:
        assert (
            git(checkout, "log", "-1", "--format=%s", "main")
            == "chore: remove term widget: gone in the record"
        )

    @XFAIL
    def test_the_commit_holds_only_the_deletion_of_the_file_of_the_term(
        self, removed: Outcome, checkout: Path
    ) -> None:
        assert (
            git(checkout, "show", "--name-status", "--format=", "main")
            == "D\t.fgraph/terms/widget.toml"
        )


def named_by_an_item(cwd: Path) -> None:
    fgraph(WIDGET, cwd)
    fgraph(STORY_ABOUT_WIDGET, cwd)


def named_by_a_line(cwd: Path) -> None:
    fgraph(WIDGET, cwd)
    fgraph(GADGET, cwd)
    fgraph(["add", "story", "the title", *CRITERION, "--about", "gadget"], cwd)
    fgraph(LINE_ABOUT_WIDGET, cwd)


def named_by_a_part(cwd: Path) -> None:
    fgraph(WIDGET, cwd)
    fgraph(GADGET, cwd)
    fgraph(["relate", "widget", "part-of", "gadget"], cwd)


def named_by_a_kind(cwd: Path) -> None:
    fgraph(WIDGET, cwd)
    fgraph(GADGET, cwd)
    fgraph(["relate", "widget", "is-a", "gadget"], cwd)


def of_the_process(cwd: Path) -> None:
    fgraph(["add", "term", "story", "--means", "a work item"], cwd)


@pytest.mark.parametrize(
    ("setup", "argv", "name", "said"),
    [
        pytest.param(
            named_by_an_item,
            ["remove", "widget", "--reason", "gone"],
            "widget",
            "widget cannot be removed: S-0001 is about it",
            marks=XFAIL,
        ),
        pytest.param(
            named_by_a_line,
            ["remove", "widget", "--reason", "gone"],
            "widget",
            "widget cannot be removed: a knowledge line of S-0001 is about it",
            marks=XFAIL,
        ),
        pytest.param(
            named_by_a_part,
            ["remove", "gadget", "--reason", "gone"],
            "gadget",
            "gadget cannot be removed: widget is part-of it",
            marks=XFAIL,
        ),
        pytest.param(
            named_by_a_kind,
            ["remove", "gadget", "--reason", "gone"],
            "gadget",
            "gadget cannot be removed: widget is-a it",
            marks=XFAIL,
        ),
        pytest.param(
            of_the_process,
            ["remove", "story", "--reason", "gone"],
            "story",
            "story cannot be removed: it is a term of the process",
            marks=XFAIL,
        ),
        pytest.param(
            named_by_an_item,
            ["remove", "widget", "--superseded-by", "S-0001"],
            "widget",
            "widget is a term: it is removed with --reason alone",
            marks=XFAIL,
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
    setup: object, argv: list[str], name: str, said: str, tmp_path: Path
) -> None:
    assert callable(setup)
    setup(tmp_path)
    refused = fgraph(argv, tmp_path)
    assert (
        refused.status,
        refused.err.splitlines()[-1],
        term_file(tmp_path, name).exists(),
    ) == (2, f"fgraph: error: {said}", True)
