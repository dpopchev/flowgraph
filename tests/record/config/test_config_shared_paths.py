"""The key `development.shared_paths`: the paths two items may both name, `README.md, docs/`."""

import pytest

from flowgraph.record.config import ConfigError, make_config

pytestmark = pytest.mark.edge


@pytest.mark.parametrize("text", ["", "[development]\n"], ids=["no-table", "no-key"])
def test_the_shared_paths_are_readme_and_docs_unless_the_file_names_them(text: str) -> None:
    assert make_config(text).development.shared_paths == ("README.md", "docs/")


@pytest.mark.parametrize(
    ("written", "paths"),
    [("notes/", ("notes/",)), ("CHANGELOG.md, notes/", ("CHANGELOG.md", "notes/"))],
    ids=["one", "several"],
)
def test_the_shared_paths_are_the_comma_split_of_the_text_written(
    written: str, paths: tuple[str, ...]
) -> None:
    held = make_config(f'[development]\nshared_paths = "{written}"\n')
    assert held.development.shared_paths == paths


def test_a_blank_shared_paths_is_refused_naming_the_key() -> None:
    with pytest.raises(ConfigError, match=r"development\.shared_paths"):
        make_config('[development]\nshared_paths = " "\n')


def test_a_blank_shared_paths_is_refused_saying_it_takes_paths_separated_by_commas() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config('[development]\nshared_paths = ""\n')
    assert (
        str(refused.value) == 'development.shared_paths is "": it takes paths separated by commas'
    )
