"""Which paths a governed path governs: itself and every path under it, by whole segments."""

import pytest

from flowgraph.across.knowledge_governed import governs_path

pytestmark = pytest.mark.model


def test_a_path_is_governed_by_itself() -> None:
    assert governs_path("src/pkg", "src/pkg")


def test_a_path_under_the_governed_folder_is_governed() -> None:
    assert governs_path("src/pkg", "src/pkg/module.py")


def test_a_path_two_folders_down_is_governed() -> None:
    assert governs_path("src/pkg", "src/pkg/sub/deep.py")


def test_a_trailing_slash_on_the_governed_path_is_ignored() -> None:
    assert governs_path("src/pkg/", "src/pkg/module.py")


def test_a_trailing_slash_on_the_path_is_ignored() -> None:
    assert governs_path("src/pkg", "src/pkg/")


def test_a_prefix_of_letters_is_not_a_prefix_of_segments() -> None:
    assert not governs_path("src/pkg", "src/pkgx/other.py")


def test_a_parent_is_not_governed_by_its_child() -> None:
    assert not governs_path("src/pkg/module.py", "src/pkg")


def test_a_path_outside_the_governed_path_is_not_governed() -> None:
    assert not governs_path("src/pkg", "src/other.py")
