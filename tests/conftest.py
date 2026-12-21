"""The report of a test run: with --slowest-file, the run writes its slowest tests there.

The file is a markdown table, one row per test -- its module, its name inside the module, and its
seconds over setup, call and teardown -- the slowest first, rewritten by every run that passes the
option. `make test` passes it; other runs leave the last report alone.

The conftest also clears the lock that a run which ended without cleaning up left on its
directory under the temporary root, so pytest keeps the last three runs as it means to. A lock
whose process still runs stays, and a run given --basetemp keeps no numbered run to clear.

It also sets GIT_CEILING_DIRECTORIES to the base temporary directory, so no git command of a test
climbs above it into a repository that encloses the temporary root.

A test that starts fgraph as a process (its module, its script, or a shell line naming it) fails
naming the command, unless it is the smoke test or one of PROCESS_TESTS (F-0047, U-0091).
"""

import errno
import getpass
import os
import re
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

SLOWEST = 10


@dataclass(frozen=True)
class Timing:
    """One test of the run and the seconds it took over setup, call and teardown."""

    nodeid: str
    seconds: float


def totals(reports: Iterable[pytest.TestReport]) -> dict[str, float]:
    """Sum each test's phase durations by its node id."""
    seconds: dict[str, float] = {}
    for report in reports:
        seconds[report.nodeid] = seconds.get(report.nodeid, 0.0) + report.duration
    return seconds


def slowest(seconds: Mapping[str, float], count: int) -> list[Timing]:
    """The count slowest tests, the slowest first."""
    ranked = sorted(seconds.items(), key=lambda item: item[1], reverse=True)
    return [Timing(nodeid, total) for nodeid, total in ranked[:count]]


def table(timings: Iterable[Timing]) -> str:
    """The markdown table of the timings; the node id splits at its first `::`.

    >>> print(table([Timing("tests/test_a.py::TestA::test_b", 0.25)]), end="")
    | module | test | seconds |
    |---|---|---:|
    | tests/test_a.py | TestA::test_b | 0.250 |
    """
    rows = [
        f"| {module} | {test} | {timing.seconds:.3f} |"
        for timing in timings
        for module, _, test in [timing.nodeid.partition("::")]
    ]
    return "\n".join(["| module | test | seconds |", "|---|---|---:|", *rows]) + "\n"


def write_slowest(path: Path, text: str) -> None:
    """Write the report, creating its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def dead_locks(pids: Mapping[Path, int], running: Callable[[int], bool]) -> list[Path]:
    """The lock files whose process no longer runs."""
    return [lock for lock, pid in pids.items() if not running(pid)]


def read_pids(root: Path) -> dict[Path, int]:
    """The pid each run lock under root holds; a lock with no positive pid in it is left out."""
    pids: dict[Path, int] = {}
    for lock in root.glob("pytest-*/.lock"):
        with suppress(OSError, ValueError):
            pid = int(lock.read_text(encoding="utf-8"))
            if pid > 0:
                pids[lock] = pid
    return pids


def process_runs(pid: int) -> bool:
    """Whether a process with this pid runs, asked by signal 0, which sends nothing."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@pytest.fixture(scope="session", autouse=True)
def _clear_dead_run_locks(
    request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory
) -> None:
    if request.config.getoption("basetemp") is not None:
        return
    root = tmp_path_factory.getbasetemp().parent
    for lock in dead_locks(read_pids(root), process_runs):
        with suppress(OSError):
            lock.unlink()


@pytest.fixture(autouse=True, scope="session")
def _git_ceiling(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Keep every test from finding a git repository above the base temporary directory.

    Git never enters the ceiling directory itself or above, so every tmp_path and every mktemp
    directory (all children of the base) is inside it and a repository made there is found as
    before, while a TMPDIR inside a stray enclosing repository no longer lets a test commit into
    it; it is session-scoped so fixtures of wider scope are covered too.
    """
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path_factory.getbasetemp()))
        yield


PROCESS_OF_FGRAPH = re.compile(r"flowgraph\.(cli|entry)|(^|[\s/])fgraph(\s|$)")


def starts_fgraph(argv: object) -> bool:
    """Whether a command line starts fgraph: its module, or its script, alone or inside a shell.

    >>> starts_fgraph(["python", "-m", "flowgraph.cli", "status"])
    True
    >>> starts_fgraph(["sh", "-c", "fgraph status"])
    True
    >>> starts_fgraph(["git", "status"])
    False
    """
    if isinstance(argv, (str, os.PathLike)):
        return PROCESS_OF_FGRAPH.search(os.fsdecode(argv)) is not None
    if isinstance(argv, Sequence):
        return PROCESS_OF_FGRAPH.search(" ".join(os.fsdecode(part) for part in argv)) is not None
    return False


# The tests that may start fgraph as a process (U-0091#2), by module or by `module::Class`: the
# smoke test of the installed script, the pages of the docs and the usage of the README, the race
# of two starts at one time on real git (B-0036), the pipe of fgraph watch and the reader of fgraph
# mcp that has closed (B-0234).
# tests/mcp/stdio/test_protocol_streams.py starts `python -c`, not fgraph, so it is no entry.
PROCESS_TESTS = (
    "tests/functional/test_smoke_process.py",
    "tests/functional/test_quickstart.py",
    "tests/functional/test_readme.py",
    "tests/functional/test_guides.py",
    "tests/functional/test_agents.py",
    "tests/functional/test_starts_at_one_time.py::TestTwoStartsAtOneTimeAsProcesses",
    "tests/status/watch/test_pipe.py",
    "tests/functional/test_reader_gone.py::test_fgraph_into_a_reader_that_has_closed_exits_141_and_writes_nothing_on_stderr",
    "tests/functional/test_reader_gone_check.py::test_a_commit_into_a_reader_that_closes_during_its_check_is_made_and_exits_141",
    "tests/functional/test_mcp_closed_reader.py::test_fgraph_mcp_whose_reader_has_closed_exits_0_and_writes_nothing_to_stderr",
    "tests/functional/test_mcp_check_output.py",
    "tests/functional/test_closed_streams.py::test_a_success_with_stderr_closed_exits_0_as_a_process",
    "tests/functional/test_closed_streams.py::test_a_refusal_with_stderr_closed_exits_2_as_a_process",
    "tests/functional/test_closed_streams.py::test_an_add_term_with_stderr_closed_writes_its_term_as_a_process",
    "tests/functional/test_closed_streams.py::test_status_with_stdout_closed_exits_0_and_prints_no_traceback_as_a_process",
    "tests/functional/test_closed_streams.py::test_a_success_with_all_three_closed_exits_0_as_a_process",
    "tests/functional/test_closed_streams.py::test_a_file_opened_after_a_start_with_stderr_closed_does_not_take_number_2_as_a_process",
    "tests/functional/test_closed_streams.py::test_a_complete_with_stderr_closed_and_a_check_printing_to_it_ends_0_as_a_process",
    "tests/functional/test_closed_streams.py::test_fgraph_mcp_with_stdin_closed_exits_0_and_writes_nothing_to_stderr_as_a_process",
    "tests/functional/test_closed_streams.py::test_fgraph_mcp_with_stdout_closed_exits_0_and_writes_nothing_to_stderr_as_a_process",
)


def may_start_fgraph(nodeid: str, listed: Iterable[str] = PROCESS_TESTS) -> bool:
    """Whether the test of that node id is, or lies inside, an entry of the list.

    >>> may_start_fgraph("tests/status/watch/test_pipe.py::test_it")
    True
    >>> may_start_fgraph("tests/functional/test_starts_at_one_time.py::test_other")
    False
    """
    return any(nodeid == entry or nodeid.startswith(f"{entry}::") for entry in listed)


def running_test() -> str:
    """The node id of the test pytest is running, in setup, call or teardown; empty outside one."""
    return os.environ.get("PYTEST_CURRENT_TEST", "").rpartition(" (")[0]


@pytest.fixture(scope="session", autouse=True)
def _no_fgraph_process() -> Iterator[None]:
    """Fail a test that starts fgraph as a process, naming the command.

    A test drives fgraph in process; the tests of PROCESS_TESTS (U-0091#2) are the only exceptions.
    """
    original = subprocess.Popen.__init__

    def guarded(self: subprocess.Popen[Any], args: Any, *rest: Any, **named: Any) -> None:
        if starts_fgraph(args) and not may_start_fgraph(running_test()):
            raise AssertionError(f"a test started fgraph as a process: {args!r}")
        original(self, args, *rest, **named)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(subprocess.Popen, "__init__", guarded)
        yield


def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> None:
    """End the run at the first test whose setup or body meets a full temporary directory.

    A full temporary directory (ENOSPC) fails every later test in its fixture with no word of the
    cause, so the run stops at once and names the directory.
    """
    if call.excinfo is None:
        return
    error = call.excinfo.value
    if isinstance(error, OSError) and error.errno == errno.ENOSPC:
        root = Path(tempfile.gettempdir()) / f"pytest-of-{getpass.getuser()}"
        pytest.exit(
            f"the temporary directory {tempfile.gettempdir()} is full: "
            f"pytest keeps its runs under {root}",
            returncode=1,
        )


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--slowest-file",
        metavar="PATH",
        default=None,
        help=f"write the {SLOWEST} slowest tests of this run to PATH as a markdown table",
    )


def pytest_terminal_summary(
    terminalreporter: pytest.TerminalReporter, config: pytest.Config
) -> None:
    path = config.getoption("slowest_file")
    if path is None:
        return
    reports = (
        report
        for reports in terminalreporter.stats.values()
        for report in reports
        if isinstance(report, pytest.TestReport)
    )
    write_slowest(Path(path), table(slowest(totals(reports), SLOWEST)))
