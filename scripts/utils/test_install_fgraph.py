"""install_fgraph.py: the versions in order, the link moved last and only up, the five kept."""

import importlib.util
from collections.abc import Sequence
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "install_fgraph", Path(__file__).with_name("install_fgraph.py")
)
assert SPEC is not None and SPEC.loader is not None
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


def installed(root: Path, version: str) -> Path:
    """A whole version in root, its fgraph a script that says the version."""
    dest = root / version
    (dest / "bin").mkdir(parents=True)
    (dest / "bin" / "fgraph").write_text(f"#!/bin/sh\necho fgraph {version}\n")
    (dest / "bin" / "fgraph").chmod(0o755)
    (dest / helper.MARK).write_text(version + "\n")
    return dest


class FakeRun:
    """A run that makes the folder uv venv names, with a fgraph that says its version."""

    def __init__(self, failing: bool = False) -> None:
        self.calls: list[Sequence[str]] = []
        self.failing = failing

    def __call__(self, command: Sequence[str]) -> str:
        self.calls.append(command)
        if command[:2] == ["uv", "venv"]:
            dest = Path(command[-1])
            installed(dest.parent, dest.name).joinpath(helper.MARK).unlink()
        if self.failing and command[:3] == ["uv", "pip", "install"]:
            raise RuntimeError("uv could not install the wheel")
        if command[-1] == "--version":
            return f"fgraph {Path(command[0]).parents[1].name}\n"
        return ""


def wheel(tmp_path: Path, version: str) -> Path:
    return tmp_path / f"flowgraph-{version}-py3-none-any.whl"


def test_a_version_is_ordered_by_its_numbers_and_a_folder_not_whole_is_left_out(
    tmp_path: Path,
) -> None:
    for version in ("0.9.0", "0.10.0", "0.2.0"):
        installed(tmp_path, version)
    (tmp_path / "0.11.0").mkdir()
    assert [each.name for each in helper.installed(tmp_path)] == ["0.2.0", "0.9.0", "0.10.0"]


def test_a_version_already_there_runs_nothing_and_leaves_the_link(tmp_path: Path) -> None:
    root, bin_dir = tmp_path / "root", tmp_path / "bin"
    installed(root, "0.59.0")
    run = FakeRun()
    said = helper.install(wheel(tmp_path, "0.59.0"), root, bin_dir, "3.14", 5, run)
    assert "nothing installed" in said
    assert run.calls == [] and not (bin_dir / "fgraph").exists()


def test_a_new_version_is_linked_and_one_below_the_latest_leaves_the_link(tmp_path: Path) -> None:
    root, bin_dir = tmp_path / "root", tmp_path / "bin"
    helper.install(wheel(tmp_path, "0.10.0"), root, bin_dir, "3.14", 5, FakeRun())
    assert (bin_dir / "fgraph").resolve() == root / "0.10.0" / "bin" / "fgraph"
    said = helper.install(wheel(tmp_path, "0.9.0"), root, bin_dir, "3.14", 5, FakeRun())
    assert "link stays on 0.10.0" in said
    assert (bin_dir / "fgraph").resolve() == root / "0.10.0" / "bin" / "fgraph"
    assert (root / "0.9.0" / helper.MARK).is_file()


def test_a_failed_install_leaves_no_folder_and_the_link_where_it_was(tmp_path: Path) -> None:
    root, bin_dir = tmp_path / "root", tmp_path / "bin"
    helper.install(wheel(tmp_path, "0.58.0"), root, bin_dir, "3.14", 5, FakeRun())
    with pytest.raises(RuntimeError):
        helper.install(wheel(tmp_path, "0.59.0"), root, bin_dir, "3.14", 5, FakeRun(failing=True))
    assert not (root / "0.59.0").exists()
    assert (bin_dir / "fgraph").resolve() == root / "0.58.0" / "bin" / "fgraph"


def test_the_latest_five_are_kept_and_never_the_version_the_link_names(tmp_path: Path) -> None:
    root, bin_dir = tmp_path / "root", tmp_path / "bin"
    for version in ("0.9.0", "0.10.0", "0.11.0", "0.12.0", "0.13.0"):
        installed(root, version)
    helper.install(wheel(tmp_path, "0.14.0"), root, bin_dir, "3.14", 5, FakeRun())
    assert [each.name for each in helper.installed(root)] == [
        "0.10.0", "0.11.0", "0.12.0", "0.13.0", "0.14.0",
    ]  # fmt: skip
    helper.prune(root, 2, root / "0.11.0")
    assert [each.name for each in helper.installed(root)] == ["0.11.0", "0.13.0", "0.14.0"]
