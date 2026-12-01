"""The rule git ignores a path by, and whether it names the record (B-0043).

The adapter runs against the real git in tmp_path, its identity from the environment and no git
config read; the view is a model on values.
"""

import subprocess
from pathlib import Path

import pytest

from flowgraph.development.ignore_git import IgnoreRule, ignore_rule, names_itself

pytestmark = pytest.mark.edge

RECORD = Path("/src/project/.fgraph")
TOP = Path("/src/project")


def git(cwd: Path, *args: str) -> None:
    """Run the git command in cwd; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No git config of the machine."""
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with no commit."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    return path


class TestTheRuleOfAPath:
    def test_a_star_of_the_gitignore(self, checkout: Path) -> None:
        (checkout / ".gitignore").write_text("*\n!.gitignore\n", encoding="utf-8")
        assert ignore_rule(checkout, checkout / ".fgraph") == IgnoreRule(".gitignore", 1, "*")

    def test_the_name_of_the_record(self, checkout: Path) -> None:
        (checkout / ".gitignore").write_text(".fgraph\n", encoding="utf-8")
        assert ignore_rule(checkout, checkout / ".fgraph") == IgnoreRule(".gitignore", 1, ".fgraph")

    def test_a_line_of_the_exclude_file(self, checkout: Path) -> None:
        (checkout / ".git" / "info").mkdir(exist_ok=True)
        (checkout / ".git" / "info" / "exclude").write_text("/.fgraph\n", encoding="utf-8")
        assert ignore_rule(checkout, checkout / ".fgraph") == IgnoreRule(
            ".git/info/exclude", 1, "/.fgraph"
        )

    def test_a_path_nothing_ignores(self, checkout: Path) -> None:
        assert ignore_rule(checkout, checkout / ".fgraph") is None


@pytest.mark.parametrize("pattern", [".fgraph", "/.fgraph", ".fgraph/", "/.fgraph/"])
def test_a_pattern_of_the_record_names_it(pattern: str) -> None:
    assert names_itself(IgnoreRule(".gitignore", 1, pattern), RECORD, TOP)


@pytest.mark.parametrize("pattern", ["*", ".*", "**"])
def test_a_broad_pattern_does_not_name_it(pattern: str) -> None:
    assert not names_itself(IgnoreRule(".gitignore", 1, pattern), RECORD, TOP)


def test_a_record_of_another_name_is_named_by_its_own_name() -> None:
    rule = IgnoreRule(".gitignore", 1, ".dpopchev/")
    assert names_itself(rule, TOP / ".dpopchev", TOP)


def test_the_path_from_the_top_names_a_record_below_it() -> None:
    rule = IgnoreRule(".gitignore", 1, "/sub/.fgraph")
    assert names_itself(rule, TOP / "sub" / ".fgraph", TOP)
