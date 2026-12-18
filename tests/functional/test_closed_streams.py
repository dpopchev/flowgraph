"""The criteria of B-0235 and B-0236: fgraph works as usual with a standard stream closed.

The processes are started by sh with the file closed in its own redirection (2>&-, >&-, <&-), since
only a child can start with a file closed; their node ids are entries of PROCESS_TESTS
(tests/conftest.py). The order and the errors other than EBADF are held in process on the
function, with its effects injected, so the files of the test run are never closed.
"""

import errno
import os
import subprocess
import sys
from pathlib import Path

import pytest

from flowgraph.entry import open_closed_streams

pytestmark = pytest.mark.functional

FGRAPH = f"{sys.executable} -m flowgraph.entry"


def shell(command: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run the command through sh in cwd; its output is read, its own stream redirections apply."""
    return subprocess.run(
        ["sh", "-c", command], cwd=cwd, capture_output=True, text=True, timeout=60, check=False
    )


@pytest.fixture
def record(tmp_path: Path) -> Path:
    (tmp_path / ".fgraph").mkdir()
    return tmp_path


def test_a_success_with_stderr_closed_exits_0_as_a_process(record: Path) -> None:
    done = shell(f"{FGRAPH} status 2>&-; echo $?", record)
    assert (done.stdout.splitlines()[-1], done.stderr) == ("0", "")


def test_a_refusal_with_stderr_closed_exits_2_as_a_process(record: Path) -> None:
    done = shell(f"{FGRAPH} show S-9999 2>&-; echo $?", record)
    assert (done.stdout, done.stderr) == ("2\n", "")


def test_an_add_term_with_stderr_closed_writes_its_term_as_a_process(record: Path) -> None:
    shell(f"{FGRAPH} add term customer --means 'the one who buys' 2>&-", record)
    assert "customer" in shell(f"{FGRAPH} terms", record).stdout


def test_status_with_stdout_closed_exits_0_and_prints_no_traceback_as_a_process(
    record: Path,
) -> None:
    done = shell(f"{FGRAPH} status >&-; echo $?", record)
    assert (done.stdout, done.stderr) == ("0\n", "")


def test_a_success_with_all_three_closed_exits_0_as_a_process(record: Path) -> None:
    done = shell(f"{FGRAPH} status <&- >&- 2>&-; echo $?", record)
    assert (done.stdout, done.stderr) == ("0\n", "")


def test_a_file_opened_after_a_start_with_stderr_closed_does_not_take_number_2_as_a_process(
    record: Path,
) -> None:
    probe = (
        "import os, sys; from flowgraph.entry import open_closed_streams; open_closed_streams(); "
        "print(os.open(os.devnull, os.O_RDONLY))"
    )
    done = shell(f'{sys.executable} -c "{probe}" 2>&-', record)
    assert (done.stdout, done.stderr) == ("3\n", "")


def test_a_complete_with_stderr_closed_and_a_check_printing_to_it_ends_0_as_a_process(
    tmp_path: Path,
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t"}
    identity |= {"GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    setup = [
        "git init -q -b main",
        "git commit -q --allow-empty -m init",
        f"{FGRAPH} init",
        "printf '[development]\\nenabled = true\\n' >> .fgraph/config.toml",
        "git add -A",
        "git commit -q -m config",
        f"{FGRAPH} add story 'A thing' --given a --when b --then c",
        f"{FGRAPH} add task a --parent S-0001 --output x.txt --check 'echo e >&2; test -f x.txt'",
        f"{FGRAPH} start S-0001",
    ]
    set_up = subprocess.run(
        ["sh", "-c", " && ".join(setup)],
        cwd=project,
        env=os.environ | identity,
        capture_output=True,
        text=True,
        check=False,
    )
    worktree = tmp_path / "project.worktrees" / "S-0001-a-thing"
    done = subprocess.run(
        [
            "sh",
            "-c",
            f"{FGRAPH} start T-0001 && echo hi > x.txt && git add x.txt && git commit -q -m x"
            f" && {FGRAPH} complete T-0001 --commit $(git rev-parse --short HEAD) 2>&-; echo $?",
        ],
        cwd=worktree,
        env=os.environ | identity,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (set_up.returncode, done.stdout.splitlines()[-1], done.stderr) == (0, "0", "")


def test_fgraph_mcp_with_stdin_closed_exits_0_and_writes_nothing_to_stderr_as_a_process(
    record: Path,
) -> None:
    done = shell(f"{FGRAPH} mcp <&- ; echo $?", record)
    assert (done.stdout, done.stderr) == ("0\n", "")


def test_fgraph_mcp_with_stdout_closed_exits_0_and_writes_nothing_to_stderr_as_a_process(
    record: Path,
) -> None:
    done = shell(f"{FGRAPH} mcp >&- < /dev/null; echo $?", record)
    assert (done.stdout, done.stderr) == ("0\n", "")


class Files:
    """The files of a fake process: the numbers open, and the order the null device is opened in."""

    def __init__(self, open_numbers: set[int], broken: dict[int, int] | None = None) -> None:
        self.open_numbers = open_numbers
        self.broken = broken or {}
        self.opened: list[int] = []

    def fstat(self, number: int) -> None:
        if number in self.broken:
            raise OSError(self.broken[number], "broken")
        if number not in self.open_numbers:
            raise OSError(errno.EBADF, "closed")

    def open_null(self) -> int:
        number = min(n for n in range(3) if n not in self.open_numbers)
        self.open_numbers.add(number)
        self.opened.append(number)
        return number


def opened_on(files: Files, streams: dict[str, object]) -> None:
    """Run the function on the fake files and the dict of streams, in place of those of sys."""
    open_closed_streams(
        files.fstat,
        files.open_null,
        lambda number, mode: (number, mode),
        streams.get,
        streams.__setitem__,
    )


def test_the_closed_files_are_opened_on_the_null_device_in_the_order_0_1_2() -> None:
    files = Files(set())
    opened_on(files, {})
    assert files.opened == [0, 1, 2]


def test_an_open_file_is_left_as_it_is() -> None:
    files = Files({0, 1})
    opened_on(files, {})
    assert files.opened == [2]


def test_a_stream_that_is_none_becomes_a_stream_on_its_file() -> None:
    files = Files({0, 1})
    streams: dict[str, object] = {"stdin": "in", "stdout": "out", "stderr": None}
    opened_on(files, streams)
    assert streams == {"stdin": "in", "stdout": "out", "stderr": (2, "w")}


def test_an_error_other_than_ebadf_is_raised() -> None:
    files = Files({0, 1, 2}, {1: errno.EIO})
    with pytest.raises(OSError, match="broken") as raised:
        opened_on(files, {})
    assert raised.value.errno == errno.EIO
