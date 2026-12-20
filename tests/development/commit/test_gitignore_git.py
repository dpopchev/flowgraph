"""The line of a folder in the .gitignore of the top: what git is asked and what is written.

The adapters run against the real git in tmp_path, its identity from the environment and no git
config of the machine read; the view of the bytes is a model on values.
"""

import os
import subprocess
from pathlib import Path

import pytest

from flowgraph.development.git_command import GitError
from flowgraph.development.gitignore_git import appended, escaped, ignore_folder, shared_ignores

pytestmark = pytest.mark.edge


def git(cwd: Path, *args: str) -> None:
    """Run the git command in cwd; fails the test on a non-zero exit."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """No git config of the machine, and an identity for the commits of a test."""
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "a")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "a@a")


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """A git repository on main with one commit."""
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("a project\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "-m", "first")
    return path


def holding(checkout: Path, text: str) -> None:
    """Make the .gitignore of the checkout hold the text, and commit it."""
    (checkout / ".gitignore").write_text(text, encoding="utf-8")
    git(checkout, "add", ".gitignore")
    git(checkout, "commit", "--quiet", "-m", "ignore")


class TestWhatTheRepositoryIgnores:
    @pytest.mark.parametrize(
        "text",
        [
            "local\n",
            "local/\n",
            "/local/\n",
            "**/local/\n",
            "*\n!/.gitignore\n",
            "!/local/\n/local/\n",
        ],
    )
    def test_a_rule_of_the_gitignore_that_ignores_the_folder(
        self, checkout: Path, text: str
    ) -> None:
        holding(checkout, text)
        assert shared_ignores(checkout, checkout / "local")

    @pytest.mark.parametrize("text", ["", "build/\n", "!local/\n", "/local/\n!/local/\n"])
    def test_no_rule_or_a_rule_that_re_includes_it(self, checkout: Path, text: str) -> None:
        holding(checkout, text)
        assert not shared_ignores(checkout, checkout / "local")

    def test_a_star_that_re_includes_the_folder_ignores_nothing_under_it(
        self, checkout: Path
    ) -> None:
        holding(checkout, "*\n!/.gitignore\n!/local/\n!/local/**\n")
        assert not shared_ignores(checkout, checkout / "local")

    def test_the_exclude_file_is_not_shared(self, checkout: Path) -> None:
        (checkout / ".git" / "info" / "exclude").write_text("local/\n", encoding="utf-8")
        assert not shared_ignores(checkout, checkout / "local")

    def test_the_global_ignore_file_is_not_shared(
        self, checkout: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / "global").write_text("local/\n", encoding="utf-8")
        config = tmp_path / "gitconfig"
        config.write_text(f"[core]\n\texcludesFile = {tmp_path / 'global'}\n", encoding="utf-8")
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
        assert not shared_ignores(checkout, checkout / "local")

    def test_a_folder_outside_the_work_tree_is_refused(
        self, checkout: Path, tmp_path: Path
    ) -> None:
        with pytest.raises(GitError, match="check-ignore"):
            shared_ignores(checkout, tmp_path / "elsewhere" / "local")

    def test_a_gitignore_in_a_folder_with_a_colon_in_its_name(self, checkout: Path) -> None:
        (checkout / "a:b").mkdir()
        (checkout / "a:b" / ".gitignore").write_text("local/\n", encoding="utf-8")
        assert shared_ignores(checkout, checkout / "a:b" / "local")

    def test_a_pattern_that_is_not_utf_8(self, checkout: Path) -> None:
        (checkout / ".gitignore").write_bytes(b"loc[\xe9a]l/\n")
        assert shared_ignores(checkout, checkout / "local")


class TestTheBytesWithTheLine:
    def test_a_missing_file_is_the_line_alone(self) -> None:
        assert appended(None, "/local/") == b"/local/\n"

    def test_every_byte_is_kept(self) -> None:
        assert appended(b"caf\xe9/\n", "/local/") == b"caf\xe9/\n/local/\n"

    def test_a_last_line_with_no_line_end_gets_one_first(self) -> None:
        assert appended(b"build/", "/local/") == b"build/\n/local/\n"

    def test_the_line_ends_of_a_crlf_file_are_kept(self) -> None:
        assert appended(b"build/\r\n*.pyc", "/local/") == b"build/\r\n*.pyc\r\n/local/\r\n"


class TestTheLineOfAPath:
    @pytest.mark.parametrize(
        ("name", "line"),
        [
            ("a*b", r"a\*b"),
            ("a?b", r"a\?b"),
            ("a[1]", r"a\[1]"),
            ("a\\b", "a\\\\b"),
            ("a /b", r"a\ /b"),
            ("plain", "plain"),
        ],
    )
    def test_a_character_git_reads_as_a_pattern_is_escaped(self, name: str, line: str) -> None:
        assert escaped(name) == line


class TestIgnoreFolder:
    def test_makes_the_file_with_the_line_alone(self, checkout: Path) -> None:
        change = ignore_folder(checkout, checkout / "local")
        assert (change and change.written, (checkout / ".gitignore").read_bytes()) == (
            True,
            b"/local/\n",
        )

    def test_names_the_path_from_the_top_of_a_folder_below_it(self, checkout: Path) -> None:
        (checkout / "sub").mkdir()
        change = ignore_folder(checkout, checkout / "sub" / "local")
        assert change is not None and change.line == "/sub/local/"

    def test_writes_nothing_where_the_gitignore_ignores_it_already(self, checkout: Path) -> None:
        holding(checkout, "local/\n")
        assert ignore_folder(checkout, checkout / "local") is None

    def test_a_file_with_no_change_not_committed_is_clean(self, checkout: Path) -> None:
        holding(checkout, "build/\n")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and change.clean

    def test_a_file_with_a_change_not_committed_is_not_clean(self, checkout: Path) -> None:
        holding(checkout, "build/\n")
        (checkout / ".gitignore").write_text("build/\ndist/\n", encoding="utf-8")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.clean

    def test_a_file_git_does_not_track_yet_is_not_clean(self, checkout: Path) -> None:
        (checkout / ".gitignore").write_text("build/\n", encoding="utf-8")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.clean

    def test_a_file_git_does_not_track_yet_is_not_clean_whatever_the_status_setting(
        self, checkout: Path
    ) -> None:
        git(checkout, "config", "status.showUntrackedFiles", "no")
        (checkout / ".gitignore").write_text("build/\n", encoding="utf-8")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.clean

    def test_puts_the_bytes_back(self, checkout: Path) -> None:
        holding(checkout, "build/")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None
        change.put_back()
        assert (checkout / ".gitignore").read_bytes() == b"build/"

    def test_puts_back_no_file_where_there_was_none(self, checkout: Path) -> None:
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None
        change.put_back()
        assert not (checkout / ".gitignore").exists()

    def test_leaves_a_symbolic_link_as_it_is(self, checkout: Path) -> None:
        (checkout / "real.ign").write_text("build/\n", encoding="utf-8")
        (checkout / ".gitignore").symlink_to("real.ign")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.written
        assert (checkout / "real.ign").read_text(encoding="utf-8") == "build/\n"

    @pytest.mark.skipif(os.geteuid() == 0, reason="root writes a file that is read only")
    def test_leaves_a_read_only_file_as_it_is(self, checkout: Path) -> None:
        holding(checkout, "build/\n")
        (checkout / ".gitignore").chmod(0o444)
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.written
        assert (checkout / ".gitignore").read_text(encoding="utf-8") == "build/\n"

    def test_a_local_that_links_out_of_the_repository_gets_no_line(
        self, checkout: Path, tmp_path: Path
    ) -> None:
        (tmp_path / "away").mkdir()
        (checkout / "local").symlink_to(tmp_path / "away")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.written
        assert not (checkout / ".gitignore").exists()

    def test_a_local_that_links_inside_the_repository_gets_no_line(self, checkout: Path) -> None:
        (checkout / "elsewhere").mkdir()
        (checkout / "local").symlink_to("elsewhere")
        change = ignore_folder(checkout, checkout / "local")
        assert change is not None and not change.written

    def test_a_record_in_a_folder_with_pattern_characters_gets_a_line_of_its_own(
        self, checkout: Path
    ) -> None:
        (checkout / "a[1]").mkdir()
        ignore_folder(checkout, checkout / "a[1]" / "local")
        assert (checkout / ".gitignore").read_bytes() == b"/a\\[1]/local/\n"

    def test_that_line_ignores_its_own_local_alone(self, checkout: Path) -> None:
        (checkout / "a[1]").mkdir()
        (checkout / "a1").mkdir()
        ignore_folder(checkout, checkout / "a[1]" / "local")
        assert not shared_ignores(checkout, checkout / "a1" / "local")


class TestALocalThatIsASymbolicLink:
    @pytest.fixture
    def link(self, checkout: Path, tmp_path: Path) -> Path:
        """A local that is a symbolic link to a folder outside the repository."""
        (tmp_path / "away").mkdir()
        (checkout / "local").symlink_to(tmp_path / "away")
        return checkout / "local"

    @pytest.mark.parametrize("text", ["local\n", "/local\n"])
    def test_a_rule_that_names_the_link_takes_no_line(
        self, checkout: Path, link: Path, text: str
    ) -> None:
        holding(checkout, text)
        assert ignore_folder(checkout, link) is None

    @pytest.mark.parametrize("text", ["local/\n", "/local/\n"])
    def test_a_rule_that_names_only_a_folder_does_not_ignore_the_link(
        self, checkout: Path, link: Path, text: str
    ) -> None:
        holding(checkout, text)
        assert not shared_ignores(checkout, link)

    @pytest.mark.parametrize("text", ["local/\n", "/local/\n"])
    def test_a_link_the_rules_do_not_ignore_is_named_by_the_change(
        self, checkout: Path, link: Path, text: str
    ) -> None:
        holding(checkout, text)
        change = ignore_folder(checkout, link)
        assert change is not None and change.why_not == "local is a symbolic link"

    def test_a_later_re_include_takes_the_link_back_in_and_it_is_named(
        self, checkout: Path, link: Path
    ) -> None:
        holding(checkout, "local\n!local\n")
        change = ignore_folder(checkout, link)
        assert change is not None and change.why_not == "local is a symbolic link"

    def test_a_link_to_nothing_that_a_rule_names_takes_no_line(
        self, checkout: Path, tmp_path: Path
    ) -> None:
        (checkout / "local").symlink_to(tmp_path / "nothing")
        holding(checkout, "local\n")
        assert ignore_folder(checkout, checkout / "local") is None
