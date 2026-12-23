"""The paths about.exclude names cover what is under them, and what only shares their spelling not
(S-0402)."""

import pytest

from flowgraph.shortfall.exclude import is_excluded

pytestmark = pytest.mark.edge

FOLDER = ("src/shop/plumbing",)


@pytest.mark.parametrize(
    "path", ["src/shop/plumbing", "src/shop/plumbing/helpers.py", "src/shop/plumbing/a/b.py"]
)
def test_a_folder_covers_itself_and_every_path_below_it(path: str) -> None:
    assert is_excluded(path, FOLDER) is True


@pytest.mark.parametrize("path", ["src/shop/plumbing_extra/a.py", "src/shop/order/order.py"])
def test_a_folder_covers_no_path_that_only_shares_its_spelling(path: str) -> None:
    assert is_excluded(path, FOLDER) is False


def test_a_path_that_names_one_file_covers_that_file_alone() -> None:
    assert is_excluded("src/shop/plumbing/other.py", ("src/shop/plumbing/helpers.py",)) is False


def test_no_excluded_path_covers_nothing() -> None:
    assert is_excluded("src/shop/plumbing/helpers.py", ()) is False
