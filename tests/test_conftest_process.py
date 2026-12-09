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


AS_METHOD = (
    "import subprocess, sys\n\n"
    "class TestTwoStartsAtOneTimeAsProcesses:\n"
    "    def test_it(self):\n"
    '        done = subprocess.run([sys.executable, "-m", "flowgraph.cli", "--version"],'
    " capture_output=True)\n"
    "        assert done.returncode == 0\n"
)
QUICKSTART = "tests/functional/test_quickstart.py"
RACE = "tests/functional/test_starts_at_one_time.py"


def session(
    pytester: pytest.Pytester,
    monkeypatch: pytest.MonkeyPatch,
    guarded: bool,
    module: str = "test_sample.py",
    source: str = STARTS_FGRAPH,
) -> pytest.RunResult:
    """Run the throwaway test that starts fgraph, with the guard on or off, in the module given."""
    if guarded:
        monkeypatch.setenv("FGRAPH_NO_PROCESS", "1")
    else:
        monkeypatch.delenv("FGRAPH_NO_PROCESS", raising=False)
    pytester.makeini("[pytest]\n")
    pytester.makeconftest(CONFTEST)
    (pytester.path / module).parent.mkdir(parents=True, exist_ok=True)
    (pytester.path / module).write_text(source, encoding="utf-8")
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


def test_a_listed_module_may_start_fgraph_under_the_variable(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert session(pytester, monkeypatch, guarded=True, module=QUICKSTART).ret == 0


def test_a_listed_class_may_start_fgraph_under_the_variable(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert session(pytester, monkeypatch, guarded=True, module=RACE, source=AS_METHOD).ret == 0


def test_a_test_beside_the_listed_class_may_not(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert session(pytester, monkeypatch, guarded=True, module=RACE).ret == 1
