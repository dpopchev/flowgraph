"""The path a gone governed path moved to: the follower of the renames git records, a pure map."""

from collections.abc import Callable

import pytest

from flowgraph.shortfall.moves import moved_to


def exists_only(*present: str) -> Callable[[str], bool]:
    """A disk that holds exactly the paths given."""

    def exists(path: str) -> bool:
        return path in present

    return exists


@pytest.mark.view
def test_a_path_renamed_once_to_a_path_the_disk_holds_is_moved_to_it() -> None:
    assert moved_to({"src/a.py": "src/b.py"}, "src/a.py", exists_only("src/b.py")) == "src/b.py"


@pytest.mark.view
def test_a_chain_of_two_moves_is_followed_to_its_end() -> None:
    renames = {"src/a.py": "src/b.py", "src/b.py": "src/c.py"}
    assert moved_to(renames, "src/a.py", exists_only("src/c.py")) == "src/c.py"


@pytest.mark.view
def test_a_chain_whose_end_is_gone_is_moved_to_nothing() -> None:
    renames = {"src/a.py": "src/b.py", "src/b.py": "src/c.py"}
    assert moved_to(renames, "src/a.py", exists_only("src/b.py")) is None


@pytest.mark.view
def test_a_cycle_of_renames_ends_without_looping() -> None:
    renames = {"src/a.py": "src/b.py", "src/b.py": "src/a.py"}
    assert moved_to(renames, "src/a.py", exists_only("src/a.py", "src/b.py")) is None


@pytest.mark.view
def test_a_path_never_moved_is_moved_to_nothing() -> None:
    assert moved_to({"src/x.py": "src/y.py"}, "src/a.py", exists_only("src/y.py")) is None
