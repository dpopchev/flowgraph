"""The criterion of B-0234: fgraph mcp ends with 0 and prints nothing once its reader has closed.

Run as a process, the steps of the Bug as they are written: a record made by fgraph init in a git
repository, then an initialize sent to fgraph mcp whose output nobody reads. The process is started
by name, so its node id is one of PROCESS_TESTS (tests/conftest.py). The git identity comes from
the environment of the runs, never from git config.
"""

import json
import os
import subprocess
import sys
from functools import partial
from pathlib import Path

import pytest

pytestmark = pytest.mark.functional

INITIALIZE = json.dumps(
    {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "p", "version": "1"},
        },
    }
)
FGRAPH = [sys.executable, "-m", "flowgraph.entry"]
IDENTITY = {
    **os.environ,
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


def test_fgraph_mcp_whose_reader_has_closed_exits_0_and_writes_nothing_to_stderr(
    tmp_path: Path,
) -> None:
    run = partial(subprocess.run, cwd=tmp_path, check=True, capture_output=True, env=IDENTITY)
    run(["git", "init", "-q", "-b", "main"])
    run(["git", "commit", "-q", "--allow-empty", "-m", "init"])
    run([*FGRAPH, "init"])
    server = subprocess.Popen(
        [*FGRAPH, "mcp"],
        cwd=tmp_path,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert server.stdin is not None and server.stdout is not None and server.stderr is not None
    server.stdout.close()
    server.stdin.write(INITIALIZE + "\n")
    server.stdin.close()
    stderr = server.stderr.read()
    assert (server.wait(timeout=60), stderr) == (0, "")
