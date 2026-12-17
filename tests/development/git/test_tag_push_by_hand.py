"""A push of a tag a remote refuses ends with the command that pushes it, on real git."""

import subprocess
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest

from flowgraph.development.git import GitError
from flowgraph.development.release_tag import pushed_tag
from flowgraph.development.steps import NO_RELEASE
from flowgraph.development.tag_git import push_tag
from flowgraph.record import make_config

pytestmark = pytest.mark.edge

IDENTITY = {
    "GIT_AUTHOR_NAME": "a developer",
    "GIT_AUTHOR_EMAIL": "developer@example.com",
    "GIT_COMMITTER_NAME": "a developer",
    "GIT_COMMITTER_EMAIL": "developer@example.com",
}
PUSHED = make_config("[delivery]\npush = true\n")
HOOK = "#!/bin/sh\necho refused by the hook >&2\nexit 1\n"


def git(cwd: Path, *args: str) -> str:
    """The output of the git command run in cwd, stripped; fails on a non-zero exit."""
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture
def tracking(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """A repository tracking a bare origin whose hook refuses every push, v0.1.0 made."""
    for name, value in IDENTITY.items():
        monkeypatch.setenv(name, value)
    empty = tmp_path / "gitconfig"
    empty.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "--quiet", "--bare", "--initial-branch", "main", str(origin))
    path = tmp_path / "project"
    path.mkdir()
    git(path, "init", "--quiet", "--initial-branch", "main")
    (path / "README").write_text("README\n", encoding="utf-8")
    git(path, "add", "README")
    git(path, "commit", "--quiet", "--message", "write README")
    git(path, "remote", "add", "origin", str(origin))
    git(path, "push", "--quiet", "--set-upstream", "origin", "main")
    hook = origin / "hooks" / "pre-receive"
    hook.write_text(HOOK, encoding="utf-8")
    hook.chmod(0o755)
    git(path, "tag", "--annotate", "--message", "release v0.1.0", "v0.1.0")
    return path


def test_a_tag_the_remote_refuses_ends_with_the_command_that_pushes_it(tracking: Path) -> None:
    steps = replace(NO_RELEASE, push_tag=partial(push_tag, tracking))
    with pytest.raises(GitError) as error:
        pushed_tag(steps, "v0.1.0", "abc1234", PUSHED)
    ending = (
        " -- v0.1.0 is tagged at abc1234, it is not pushed"
        " -- run git push origin refs/tags/v0.1.0:refs/tags/v0.1.0"
    )
    assert str(error.value).endswith(ending)


def test_the_command_the_line_names_pushes_the_tag_once_the_remote_takes_it(
    tracking: Path, tmp_path: Path
) -> None:
    (tmp_path / "origin.git" / "hooks" / "pre-receive").unlink()
    git(tracking, "push", "origin", "refs/tags/v0.1.0:refs/tags/v0.1.0")
    assert "refs/tags/v0.1.0" in git(tracking, "ls-remote", "--tags", "origin")


def test_a_branch_that_tracks_no_remote_names_no_command(tmp_path: Path, tracking: Path) -> None:
    git(tracking, "remote", "remove", "origin")
    steps = replace(NO_RELEASE, push_tag=partial(push_tag, tracking))
    with pytest.raises(GitError) as error:
        pushed_tag(steps, "v0.1.0", "abc1234", PUSHED)
    assert "run git push" not in str(error.value)
