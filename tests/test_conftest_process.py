"""Tests for the guard against fgraph started as a process in tests/conftest.py."""

from pathlib import Path

import pytest

pytestmark = pytest.mark.edge  # each test drives the conftest in a throwaway pytest session

CONFTEST = (Path(__file__).parent / "conftest.py").read_text(encoding="utf-8")
STARTS_FGRAPH = (
    "import subprocess, sys\n\n"
    "def test_it():\n"
    '    done = subprocess.run([sys.executable, "-m", "flowgraph.cli", "--version"],'
    " capture_output=True)\n"
    "    assert done.returncode == 0\n"
)


def session(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, guarded: bool
) -> pytest.RunResult:
    """Run the throwaway test that starts fgraph, with the guard on or off."""
    if guarded:
        monkeypatch.setenv("FGRAPH_NO_PROCESS", "1")
    else:
        monkeypatch.delenv("FGRAPH_NO_PROCESS", raising=False)
    pytester.makeini("[pytest]\n")
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_sample=STARTS_FGRAPH)
    return pytester.runpytest_subprocess()


def test_a_test_that_starts_fgraph_fails_under_the_variable(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert session(pytester, monkeypatch, guarded=True).ret == 1


def test_the_failure_names_the_command(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = session(pytester, monkeypatch, guarded=True)
    result.stdout.fnmatch_lines(["*a test started fgraph as a process*flowgraph.cli*"])


def test_the_same_test_passes_without_the_variable(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert session(pytester, monkeypatch, guarded=False).ret == 0
