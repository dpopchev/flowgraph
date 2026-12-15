"""The marker a passing make check leaves for the commit hook of ~/.claude, in a throwaway repo."""

import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge

ROOT = Path(__file__).resolve().parents[3]
MK_FILES = ("Makefile", "mk/logging.mk", "mk/help.mk", "mk/environment.mk", "mk/aggregates.mk")
IDENTITY = {
    "GIT_AUTHOR_NAME": "lane",
    "GIT_AUTHOR_EMAIL": "lane@example.invalid",
    "GIT_COMMITTER_NAME": "lane",
    "GIT_COMMITTER_EMAIL": "lane@example.invalid",
}
FAKE_LAYER = """CHECKS += fake-check

.PHONY: fake-check
fake-check: ## Fail while the file named by FAKE_FLAG exists
\t@test ! -e "$$FAKE_FLAG"
"""


def git(repo: Path, *args: str) -> bytes:
    done = subprocess.run(
        ["git", *args], cwd=repo, env={**os.environ, **IDENTITY}, capture_output=True, check=True
    )
    return done.stdout


def digest(repo: Path) -> str:
    tree = git(repo, "diff", "HEAD") + git(repo, "status", "--porcelain")
    for rel in git(repo, "ls-files", "-o", "--exclude-standard", "-z").split(b"\0"):
        if rel:
            tree += git(repo, "hash-object", "--", rel.decode())
    return hashlib.sha256(tree).hexdigest()


def marker_file(repo: Path) -> Path:
    return repo / git(repo, "rev-parse", "--git-path", "check-passed").decode().strip()


def marker(repo: Path) -> str:
    return marker_file(repo).read_text().strip()


def make_check(repo: Path, flag: Path) -> int:
    env = {**os.environ, **IDENTITY, "FAKE_FLAG": str(flag)}
    return subprocess.run(["make", "check"], cwd=repo, env=env, capture_output=True).returncode


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for rel in MK_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, root / rel)
    (root / "mk" / "fake.mk").write_text(FAKE_LAYER)
    (root / "notes.txt").write_text("first\n")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def test_a_passing_check_leaves_the_digest_of_the_tree(repo: Path, tmp_path: Path) -> None:
    assert make_check(repo, tmp_path / "fail.flag") == 0
    assert marker(repo) == digest(repo)


def test_a_changed_tracked_file_no_longer_matches_the_marker(repo: Path, tmp_path: Path) -> None:
    make_check(repo, tmp_path / "fail.flag")
    (repo / "notes.txt").write_text("second\n")
    assert marker(repo) != digest(repo)


def test_a_passing_check_with_an_untracked_file_leaves_its_digest(
    repo: Path, tmp_path: Path
) -> None:
    (repo / "u.txt").write_text("one\n")
    assert make_check(repo, tmp_path / "fail.flag") == 0
    assert marker(repo) == digest(repo)


def test_an_untracked_file_changed_after_a_pass_no_longer_matches(
    repo: Path, tmp_path: Path
) -> None:
    (repo / "u.txt").write_text("one\n")
    make_check(repo, tmp_path / "fail.flag")
    (repo / "u.txt").write_text("two\n")
    assert marker(repo) != digest(repo)


def test_a_failing_check_removes_the_marker_of_an_earlier_pass(repo: Path, tmp_path: Path) -> None:
    make_check(repo, tmp_path / "fail.flag")
    flag = tmp_path / "fail.flag"
    flag.touch()
    make_check(repo, flag)
    assert not marker_file(repo).exists()


def test_a_passing_check_exits_zero_and_prints_its_done_line(repo: Path, tmp_path: Path) -> None:
    env = {**os.environ, **IDENTITY, "FAKE_FLAG": str(tmp_path / "fail.flag")}
    done = subprocess.run(
        ["make", "check"], cwd=repo, env=env, capture_output=True, text=True, check=True
    )
    assert "all checks passed" in done.stdout + done.stderr
