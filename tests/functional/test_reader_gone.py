"""The criterion of B-0232: fgraph ends quietly when the reader of its output closes the pipe.

In process, on the injected write that refuses, the work a command does is done whole (the item
file is written); as a process of its own, with a reader that has closed, the status is 141 and
stderr is empty (tests/conftest.py, PROCESS_TESTS).
"""

import subprocess
import sys
from pathlib import Path

import pytest

from flowgraph.cli import open_files, run
from flowgraph.reader_gone import Reader, kept_writing, status_after
from tests.functional.command import NOW, fgraph, no_limit_config, red_fails

pytestmark = pytest.mark.functional

CRITERION = ("--given", "a state", "--when", "an action", "--then", "another")
LARGE = 100_000


def refusing(text: str) -> None:
    raise BrokenPipeError


def test_an_add_whose_output_the_reader_refuses_still_writes_the_item(tmp_path: Path) -> None:
    (tmp_path / ".fgraph").mkdir()
    reader = Reader()
    status = run(
        ["add", "story", "a title", *CRITERION],
        tmp_path,
        Path.is_dir,
        kept_writing(reader, refusing),
        lambda text: None,
        open_store=open_files,
        open_git=lambda _: None,
        now=lambda: NOW,
        run_red=red_fails,
        load_config=no_limit_config,
    )
    assert (
        status_after(status, reader),
        (tmp_path / ".fgraph" / "items" / "S-0001.toml").is_file(),
    ) == (
        141,
        True,
    )


def test_fgraph_into_a_reader_that_has_closed_exits_141_and_writes_nothing_on_stderr(
    tmp_path: Path,
) -> None:
    fgraph(["add", "story", "a title", *CRITERION], tmp_path)
    fgraph(["note", "S-0001", "--finding", "x" * LARGE], tmp_path)
    argv = [sys.executable, "-m", "flowgraph.cli", "knowledge", "--unplaced", "--format", "json"]
    process = subprocess.Popen(
        argv, cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    assert process.stdout is not None
    process.stdout.close()
    assert (process.wait(timeout=60), process.stderr.read() if process.stderr else None) == (
        141,
        "",
    )
