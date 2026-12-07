"""Tests for the clearing of dead run locks in tests/conftest.py, in throwaway pytest sessions."""

import getpass
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge  # each test drives the conftest against a throwaway project

CONFTEST = (Path(__file__).parent / "conftest.py").read_text(encoding="utf-8")
TAKES_TMP_PATH = "def test_it(tmp_path):\n    assert tmp_path.is_dir()\n"


def ended_pid() -> int:
    """The pid of a process that has ended, so no process runs under it."""
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


@pytest.fixture
def temproot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder pytest keeps its numbered runs in, the one a throwaway session uses."""
    base = tmp_path / "temproot"
    monkeypatch.setenv("PYTEST_DEBUG_TEMPROOT", str(base))
    root = base / f"pytest-of-{getpass.getuser()}"
    root.mkdir(parents=True)
    return root


def lock_run(root: Path, number: int, pid: int) -> None:
    """Make run number of root, its lock holding pid."""
    run = root / f"pytest-{number}"
    run.mkdir()
    (run / ".lock").write_text(str(pid), encoding="utf-8")


def runs(root: Path) -> list[Path]:
    """The numbered run folders of root, not its pytest-current link."""
    return [path for path in root.glob("pytest-*") if path.is_dir() and not path.is_symlink()]


def names(root: Path) -> set[str]:
    return {path.name for path in runs(root)}


def locks(root: Path) -> dict[str, bool]:
    return {path.name: (path / ".lock").exists() for path in runs(root)}


def run(pytester: pytest.Pytester) -> pytest.RunResult:
    pytester.makeini("[pytest]\n")
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_sample=TAKES_TMP_PATH)
    return pytester.runpytest_inprocess()  # runpytest would pass --basetemp, which keeps no run


def test_runs_locked_by_ended_processes_are_cleared(
    pytester: pytest.Pytester, temproot: Path
) -> None:
    for number in range(5):
        lock_run(temproot, number, ended_pid())
    run(pytester)
    assert names(temproot) == {"pytest-3", "pytest-4", "pytest-5"}


def test_a_run_locked_by_a_running_process_keeps_its_lock(
    pytester: pytest.Pytester, temproot: Path
) -> None:
    lock_run(temproot, 0, os.getpid())
    for number in range(1, 5):
        lock_run(temproot, number, ended_pid())
    run(pytester)
    assert locks(temproot) == {
        "pytest-0": True,
        "pytest-3": False,
        "pytest-4": False,
        "pytest-5": False,
    }


FULL = """
import errno
import pytest

@pytest.fixture
def full_disk():
    raise OSError(errno.ENOSPC, "No space left on device")

def test_first(full_disk):
    pass

def test_second():
    pass
"""

OTHER_ERROR = """
import errno

def test_first():
    raise OSError(errno.EIO, "Input/output error")

def test_second():
    pass
"""


def full_run(pytester: pytest.Pytester, source: str) -> pytest.RunResult:
    pytester.makeini("[pytest]\n")
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_sample=source)
    return pytester.runpytest_inprocess("-v")


def test_a_full_disk_exits_with_a_failure_status(pytester: pytest.Pytester) -> None:
    assert full_run(pytester, FULL).ret != 0


def test_a_full_disk_runs_no_test_after_the_first(pytester: pytest.Pytester) -> None:
    assert "test_second" not in full_run(pytester, FULL).stdout.str()


def test_a_full_disk_names_the_directory_in_one_line(pytester: pytest.Pytester) -> None:
    lines = full_run(pytester, FULL).outlines
    assert any("is full" in line and "pytest-of-" in line for line in lines)


def test_another_oserror_fails_its_test_and_runs_the_next(pytester: pytest.Pytester) -> None:
    full_run(pytester, OTHER_ERROR).assert_outcomes(failed=1, passed=1)
