"""fgraph complete refuses a commit that renamed a file the brief does not name (B-0222).

fgraph runs in process through entry.main on real files and real git in tmp_path; the identity of
every commit comes from the environment and no git config is read.
"""

from pathlib import Path

import pytest

from tests.parser.seed_run import IDENTITY, fgraph, git

pytestmark = pytest.mark.edge

CHECK = ["--check", "test -f src/new.sh"]


@pytest.fixture(autouse=True)
def environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """The identity of every commit from the environment, and no git config of the machine."""
    for name in IDENTITY:
        monkeypatch.setenv(name, "a developer" if name.endswith("NAME") else "d@example.com")
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def renamed_in_a_worktree(
    tmp_path: Path,
    output: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> tuple[Path, str]:
    """A started Task whose brief says the output; its worktree, where src/old.sh is renamed
    to src/new.sh and committed; the sha of that commit."""
    top = tmp_path / "r"
    (top / "src").mkdir(parents=True)
    git(top, "init", "--quiet", "--initial-branch", "main")
    (top / "src" / "old.sh").write_text("".join(f"{n}\n" for n in range(20)), encoding="utf-8")
    git(top, "add", "--all")
    git(top, "commit", "--quiet", "--message", "chore: start")
    for argv in (
        ["init"],
        ["config", "set", "development.enabled", "true"],
        ["add", "story", "Say hello", "--given", "g", "--when", "w", "--then", "t"],
        ["add", "task", "Write new", "--parent", "S-0001", "--output", output, *CHECK],
        ["start", "S-0001"],
    ):
        assert fgraph(argv, top, monkeypatch, capsys).status == 0
    work = tmp_path / "r.worktrees" / "S-0001-say-hello"
    assert fgraph(["start", "T-0001"], work, monkeypatch, capsys).status == 0
    git(work, "mv", "src/old.sh", "src/new.sh")
    git(work, "commit", "--quiet", "--message", "feat: new (S-0001, T-0001)")
    return work, git(work, "rev-parse", "HEAD")


def test_a_rename_of_a_file_the_brief_does_not_name_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    work, sha = renamed_in_a_worktree(tmp_path, "src/new.sh holds it", monkeypatch, capsys)
    done = fgraph(["complete", "T-0001", "--commit", sha], work, monkeypatch, capsys)
    assert done.status == 2


def test_a_rename_of_a_file_the_brief_does_not_name_is_said_by_its_old_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    work, sha = renamed_in_a_worktree(tmp_path, "src/new.sh holds it", monkeypatch, capsys)
    done = fgraph(["complete", "T-0001", "--commit", sha], work, monkeypatch, capsys)
    said = f"T-0001 cannot complete: the commit {sha} changed what its brief does not name: "
    assert done.err.endswith(f"{said}src/old.sh\n")


def test_a_rename_of_files_the_brief_names_is_completed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    work, sha = renamed_in_a_worktree(
        tmp_path, "src/new.sh holds it, src/old.sh is gone", monkeypatch, capsys
    )
    done = fgraph(["complete", "T-0001", "--commit", sha], work, monkeypatch, capsys)
    assert done.status == 0
