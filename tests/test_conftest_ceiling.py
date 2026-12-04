"""Tests for the git ceiling of tests/conftest.py, in throwaway pytest sessions."""

import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.edge  # each test drives the conftest against a throwaway repository

CONFTEST = (Path(__file__).parent / "conftest.py").read_text(encoding="utf-8")
FINDS_NONE = (
    "import subprocess\n\n"
    "def test_it(tmp_path):\n"
    '    done = subprocess.run(["git", "rev-parse", "--show-toplevel"],'
    " cwd=tmp_path, capture_output=True)\n"
    "    assert done.returncode != 0\n"
)
FINDS_OWN = (
    "import subprocess\n\n"
    "def test_it(tmp_path):\n"
    '    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)\n'
    '    done = subprocess.run(["git", "rev-parse", "--show-toplevel"],'
    " cwd=tmp_path, capture_output=True)\n"
    "    assert done.stdout.decode().strip() == str(tmp_path.resolve())\n"
)
XFAIL = pytest.mark.xfail(
    strict=True, reason="B-0078: a test directory under a git repository sees it"
)


@pytest.fixture
def enclosing(tmp_path: Path) -> Path:
    """A git repository with no commit, inside which a throwaway session keeps its tmp_path."""
    path = tmp_path / "enclosing"
    path.mkdir()
    subprocess.run(["git", "init", "--quiet"], cwd=path, check=True)
    return path


@XFAIL
def test_a_test_directory_under_a_repository_finds_none_above_its_tmp_path(
    pytester: pytest.Pytester, enclosing: Path
) -> None:
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_sample=FINDS_NONE)
    result = pytester.runpytest_inprocess(f"--basetemp={enclosing / 'base'}")
    assert result.ret == 0


def test_a_repository_made_inside_tmp_path_is_still_found(
    pytester: pytest.Pytester, enclosing: Path
) -> None:
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(test_sample=FINDS_OWN)
    result = pytester.runpytest_inprocess(f"--basetemp={enclosing / 'base'}")
    assert result.ret == 0
