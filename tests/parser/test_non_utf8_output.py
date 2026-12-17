"""A name that is not UTF-8, printed by fgraph: each byte escaped, never a traceback (B-0214)."""

import json
import os
from pathlib import Path

import pytest

from tests.parser.seed_run import IDENTITY, fgraph, git, no_identity

pytestmark = pytest.mark.edge

NAME = os.fsdecode(b"src/caf\xe9.txt")
ESCAPED = "src/caf\\udce9.txt"
OUTPUT = "created: src/hello.sh"
CHECK = ["--check", "test -f src/hello.sh"]


@pytest.fixture
def worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    """The worktree of a started Task whose brief names src/hello.sh, holding that file and one
    whose name is not UTF-8, neither committed; the identity of a commit is from the environment."""
    for name in IDENTITY:
        monkeypatch.setenv(name, "a developer" if name.endswith("NAME") else "d@example.com")
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    top = tmp_path / "r"
    (top / "src").mkdir(parents=True)
    git(top, "init", "--quiet", "--initial-branch", "main")
    (top / "src" / "a.txt").write_text("a\n", encoding="utf-8")
    git(top, "add", "--all")
    git(top, "commit", "--quiet", "--message", "chore: start")
    for argv in (
        ["init"],
        ["config", "set", "development.enabled", "true"],
        ["add", "story", "Say hello", "--given", "g", "--when", "w", "--then", "t"],
        ["add", "task", "Write hello", "--parent", "S-0001", "--output", OUTPUT, *CHECK],
        ["start", "S-0001"],
    ):
        assert fgraph(argv, top, monkeypatch, capsys).status == 0
    work = tmp_path / "r.worktrees" / "S-0001-say-hello"
    assert fgraph(["start", "T-0001"], work, monkeypatch, capsys).status == 0
    (work / "src" / "hello.sh").write_text("hi\n", encoding="utf-8")
    (work / NAME).write_bytes(b"x")
    return work


def test_the_brief_lists_the_name_with_the_byte_escaped(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shown = fgraph(["brief", "S-0001", "--not-named"], worktree, monkeypatch, capsys)
    assert (shown.status, shown.out) == (0, f"{ESCAPED}\n")


def test_the_json_list_holds_the_escape(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shown = fgraph(
        ["brief", "S-0001", "--not-named", "--format", "json"], worktree, monkeypatch, capsys
    )
    assert shown.out == f'["{ESCAPED}"]\n'


def test_the_json_list_is_valid_utf8_that_json_loads(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shown = fgraph(
        ["brief", "S-0001", "--not-named", "--format", "json"], worktree, monkeypatch, capsys
    )
    assert json.loads(shown.out.encode("utf-8").decode("utf-8")) == [NAME]


def test_a_name_in_plain_utf8_is_printed_as_before(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (worktree / "src" / "café.txt").write_text("x", encoding="utf-8")
    shown = fgraph(["brief", "S-0001", "--not-named"], worktree, monkeypatch, capsys)
    assert shown.out.splitlines() == ["src/café.txt", ESCAPED]


def test_a_commit_that_holds_the_name_is_refused_in_one_line(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    done = fgraph(["commit", "T-0001", "--message", "feat: hello"], worktree, monkeypatch, capsys)
    assert (done.status, f"its brief does not name {ESCAPED}" in done.err) == (2, True)


def test_a_complete_at_a_commit_that_holds_the_name_is_refused_in_one_line(
    worktree: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    git(worktree, "add", "--all")
    git(worktree, "commit", "--quiet", "--message", "feat: hello (S-0001, T-0001)")
    sha = git(worktree, "rev-parse", "HEAD")
    done = fgraph(["complete", "T-0001", "--commit", sha], worktree, monkeypatch, capsys)
    assert (done.status, done.err.endswith(f"does not name: {ESCAPED}\n")) == (2, True)


def test_a_package_whose_name_is_not_utf8_is_printed_with_the_byte_escaped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    no_identity(monkeypatch, tmp_path)
    target = tmp_path / "seeded"
    fgraph(["seed", str(target), "--landed", "0"], tmp_path, monkeypatch, capsys)
    package = target / os.fsdecode(b"src/top/caf\xe9")
    package.mkdir(parents=True)
    (package / "m.py").write_text("x = 1\n", encoding="utf-8")
    shown = fgraph(["shortfall"], target, monkeypatch, capsys)
    assert (shown.status, "  caf\\udce9\n" in shown.out) == (0, True)
