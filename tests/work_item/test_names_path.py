"""A word names a path when it holds a slash and no URL, or is a name with an extension (B-0146)."""

import pytest

from flowgraph.work_item.paths import names_path

pytestmark = pytest.mark.view


@pytest.mark.parametrize("word", ["README.md", "a.py", "src/a.py", "src/flowgraph/", "a/b"])
def test_a_word_that_names_a_file_or_a_folder_is_a_path(word: str) -> None:
    assert names_path(word) is True


@pytest.mark.parametrize("word", ["0.x", "0.48.0", "1.2.beta", "e.g", "https://example.com/a"])
def test_a_dotted_word_that_is_no_file_name_is_no_path(word: str) -> None:
    assert names_path(word) is False


@pytest.mark.parametrize("word", ["delivery.push", "development.lint", "tracker.team"])
def test_a_dotted_key_of_the_configuration_is_no_path(word: str) -> None:
    assert names_path(word) is False
