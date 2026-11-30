"""The report of a test run: with --slowest-file, the run writes its slowest tests there.

The file is a markdown table, one row per test -- its module, its name inside the module, and its
seconds over setup, call and teardown -- the slowest first, rewritten by every run that passes the
option. `make test` passes it; other runs leave the last report alone.

The conftest also clears the lock that a run which ended without cleaning up left on its
directory under the temporary root, so pytest keeps the last three runs as it means to. A lock
whose process still runs stays, and a run given --basetemp keeps no numbered run to clear.
"""

import errno
import getpass
import os
import tempfile
from collections.abc import Callable, Iterable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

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
