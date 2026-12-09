"""The release store: the install of a release kept as releases/TAG.toml, journaled."""

import tomllib
from pathlib import Path
from typing import Never

import pytest

from flowgraph.store.release_store import NO_RELEASES, NoReleaseStoreError
from flowgraph.store.store import Store, open_files

pytestmark = pytest.mark.edge

TAG = "v0.32.0"
COMMAND = 'make "wheel" install'


def never(*_: object) -> Never:
    """A read or a write of the record that a release store never asks for."""
    raise AssertionError("the release store asks for no other read or write")


def without_releases() -> Store:
    """A store built without the releases of its record."""
    return Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )


def test_a_release_with_no_file_has_no_install(tmp_path: Path) -> None:
    assert open_files(tmp_path).releases.find_install(TAG) is None


def test_an_install_saved_is_found_by_its_tag(tmp_path: Path) -> None:
    store = open_files(tmp_path)
    store.releases.save_install(TAG, COMMAND)
    assert store.releases.find_install(TAG) == COMMAND


def test_an_install_saved_is_the_file_of_its_tag(tmp_path: Path) -> None:
    open_files(tmp_path).releases.save_install(TAG, COMMAND)
    written = (tmp_path / "releases" / f"{TAG}.toml").read_text(encoding="utf-8")
    assert tomllib.loads(written) == {"install": COMMAND}


def test_an_install_saved_changes_the_file_of_its_tag_alone(tmp_path: Path) -> None:
    store = open_files(tmp_path)
    store.releases.save_install(TAG, COMMAND)
    assert store.find_changed_files() == [tmp_path / "releases" / f"{TAG}.toml"]


def test_restoring_the_files_removes_the_file_of_an_install_saved(tmp_path: Path) -> None:
    store = open_files(tmp_path)
    store.releases.save_install(TAG, COMMAND)
    store.restore_files()
    assert store.releases.find_install(TAG) is None


def test_a_store_without_releases_finds_no_install() -> None:
    assert without_releases().releases.find_install(TAG) is None


def test_a_store_without_releases_refuses_a_save() -> None:
    with pytest.raises(NoReleaseStoreError):
        NO_RELEASES.save_install(TAG, COMMAND)
