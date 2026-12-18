"""The criterion of B-0238: a check that passes is not failed by a reader of fgraph that closes.

As a process, since only a real pipe closed by a real reader shows it; the node id is an entry
of PROCESS_TESTS (tests/conftest.py). The git identity comes from the environment of the child.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

FGRAPH = f"{sys.executable} -m flowgraph.entry"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"} | {
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}
CHECK = "seq 1 300000 && test -f a"


def bash(script: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-c", script],
        cwd=cwd,
        env=os.environ | IDENTITY,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def test_a_commit_into_a_reader_that_closes_during_its_check_is_made_and_exits_141(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    setup = [
        "git init -q -b main",
        "git commit -q --allow-empty -m init",
        f"{FGRAPH} init",
        f"{FGRAPH} config set development.enabled true",
        f"{FGRAPH} add story 'A file a exists' --given 'no file a' --when 'it is added'"
        " --then 'a exists'",
        f"{FGRAPH} add task 'Add the file a' --parent S-0001 --output 'file a' --check '{CHECK}'",
        f"{FGRAPH} start S-0001",
    ]
    assert bash(" && ".join(setup), project).returncode == 0
    worktree = tmp_path / "project.worktrees" / "S-0001-a-file-a-exists"
    done = bash(
        f"{FGRAPH} start T-0001 >/dev/null && echo a > a"
        f" && {FGRAPH} commit T-0001 --message 'feat: add a' | head -c 10 >/dev/null;"
        " echo ${PIPESTATUS[0]}; git log --format=%s -1; git status --short",
        worktree,
    )
    assert (done.stdout.splitlines(), done.stderr) == (["141", "feat: add a (S-0001, T-0001)"], "")
