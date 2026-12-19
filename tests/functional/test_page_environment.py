"""The environment of a page run by a test: its cd - never leaves the folder of the test."""

import subprocess
from pathlib import Path

import pytest

from tests.functional.test_quickstart import environment

pytestmark = pytest.mark.functional

LEAKS = ["OLDPWD", "PWD", "GIT_DIR", "GIT_WORK_TREE", "CDPATH"]


def test_a_cd_back_after_a_failed_cd_stays_in_the_folder_of_the_test(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "test"
    folder.mkdir()
    before = tmp_path / "before"
    before.mkdir()
    monkeypatch.setenv("OLDPWD", str(before))
    done = subprocess.run(
        ["sh", "-c", "cd ./missing 2>/dev/null; cd - >/dev/null; pwd"],
        cwd=folder,
        env=environment(tmp_path),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert (done.returncode, done.stdout) == (0, f"{folder}\n")


@pytest.mark.parametrize("name", LEAKS)
def test_the_environment_of_a_page_leaves_out_the_caller_variable(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(name, str(tmp_path))
    assert name not in environment(tmp_path)
