"""The rerun of a flaky test: one more run before the gate counts its failure, and no other.

The two tests the gate failed once under load carry the mark (U-0135): one in
tests/development/git/test_landing_git.py and one in tests/test_conftest.py. The rerun is the
pytest-rerunfailures plugin, a dev dependency; a test runs again only where it is marked.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MARKED = [
    (
        ROOT / "tests/development/git/test_landing_git.py",
        "test_a_branch_without_a_worktree_has_none",
    ),
    (ROOT / "tests/test_conftest.py", "test_report_counts_setup_and_teardown"),
]


def flaky_marks(path: Path, name: str) -> list[pytest.Mark]:
    """The flaky marks on the test name of the module at path, loaded from its file."""
    spec = importlib.util.spec_from_file_location(f"marked_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    marks = getattr(getattr(module, name), "pytestmark", [])
    return [mark for mark in marks if mark.name == "flaky"]


@pytest.mark.parametrize(("path", "name"), MARKED)
def test_the_named_test_is_marked_flaky_with_one_rerun(path: Path, name: str) -> None:
    assert [mark.kwargs for mark in flaky_marks(path, name)] == [{"reruns": 1}]


def test_a_marked_test_failing_once_is_counted_passed(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(
        """
        import pytest

        calls = []

        @pytest.mark.flaky(reruns=1)
        def test_once():
            calls.append(1)
            assert len(calls) > 1
        """
    )
    pytester.runpytest().assert_outcomes(passed=1)


def test_a_marked_test_failing_twice_fails(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(
        """
        import pytest

        @pytest.mark.flaky(reruns=1)
        def test_twice():
            assert False
        """
    )
    result = pytester.runpytest()
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    result.assert_outcomes(failed=1)


def test_a_setup_failing_once_is_run_again(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(
        """
        import pytest

        ready = []

        @pytest.fixture
        def fixture_ready():
            ready.append(1)
            assert len(ready) > 1

        @pytest.mark.flaky(reruns=1)
        def test_after_setup(fixture_ready):
            pass
        """
    )
    pytester.runpytest().assert_outcomes(passed=1)


def test_an_unmarked_test_failing_once_is_not_run_again(pytester: pytest.Pytester) -> None:
    pytester.makepyfile(
        """
        calls = []

        def test_plain():
            calls.append(1)
            assert len(calls) > 1
        """
    )
    result = pytester.runpytest()
    assert result.ret == pytest.ExitCode.TESTS_FAILED
    result.assert_outcomes(failed=1)
