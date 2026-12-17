"""The dotted names of the keys the file may hold are read from its one model (B-0226)."""

import pytest

from flowgraph.record.config_file import dotted_keys

pytestmark = pytest.mark.view


@pytest.mark.parametrize(
    "key", ["delivery.push", "development.lint", "tracker.team", "tracker.type-feature"]
)
def test_a_key_of_the_file_is_read_dotted(key: str) -> None:
    assert key in dotted_keys()


@pytest.mark.parametrize("word", ["delivery.pushed", "delivery", "v0.1.0"])
def test_a_word_that_is_no_key_of_the_file_is_not_one(word: str) -> None:
    assert word not in dotted_keys()
