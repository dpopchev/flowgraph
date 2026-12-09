"""The key `development.test_paths`: the paths of the tests, `tests/` unless the file names others."""

import pytest

from flowgraph.record.config import ConfigError, make_config

pytestmark = pytest.mark.edge


@pytest.mark.parametrize("text", ["", "[development]\n"], ids=["no-table", "no-key"])
def test_the_test_paths_are_tests_unless_the_file_names_them(text: str) -> None:
    assert make_config(text).development.test_paths == ("tests/",)


@pytest.mark.parametrize(
    ("written", "paths"),
    [("spec/", ("spec/",)), ("tests/, spec/", ("tests/", "spec/"))],
    ids=["one", "several"],
)
def test_the_test_paths_are_the_comma_split_of_the_text_written(
    written: str, paths: tuple[str, ...]
) -> None:
    assert make_config(f'[development]\ntest_paths = "{written}"\n').development.test_paths == paths


def test_a_blank_test_paths_is_refused_naming_the_key() -> None:
    with pytest.raises(ConfigError, match="development.test_paths"):
        make_config('[development]\ntest_paths = " "\n')
