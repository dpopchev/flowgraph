"""installed_version of src/flowgraph/mcp/stdio.py is the latest folder beside its own."""

import sys
from pathlib import Path

import pytest

from flowgraph.mcp.stdio import installed_version


def version_folder(root: Path, version: str, whole: bool = True) -> None:
    (root / version).mkdir(parents=True)
    if whole:
        (root / version / ".installed").write_text(version + "\n")


@pytest.fixture
def running_from(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder of version 0.9.0, the one this server runs from."""
    version_folder(tmp_path, "0.9.0")
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "0.9.0"))
    return tmp_path


@pytest.mark.model
def test_the_latest_whole_version_beside_the_running_one_is_installed(running_from: Path) -> None:
    version_folder(running_from, "0.10.0")
    version_folder(running_from, "0.11.0", whole=False)
    assert installed_version("0.9.0") == "0.10.0"


@pytest.mark.model
def test_a_server_run_from_no_folder_of_versions_answers_the_running_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "prefix", str(tmp_path / "tools" / "flowgraph"))
    assert installed_version("0.58.0") == "0.58.0"


@pytest.mark.model
def test_the_folder_of_the_running_version_gone_still_answers(running_from: Path) -> None:
    (running_from / "0.9.0" / ".installed").unlink()
    (running_from / "0.9.0").rmdir()
    assert installed_version("0.9.0") == "0.9.0"
