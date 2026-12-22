"""The key `about.regions`: the folders fgraph about reads, `src` unless the file names others."""

import pytest

from flowgraph.across.record_setting import show_config
from flowgraph.record.config import ConfigError, make_config

pytestmark = pytest.mark.edge


@pytest.mark.parametrize("text", ["", "[about]\n"], ids=["no-table", "no-key"])
def test_the_regions_are_the_source_folder_unless_the_file_names_them(text: str) -> None:
    assert make_config(text).about.regions == ("src",)


@pytest.mark.parametrize(
    ("written", "regions"),
    [("lib", ("lib",)), ("chapters, lib/", ("chapters", "lib"))],
    ids=["one", "several"],
)
def test_the_regions_are_the_comma_split_of_the_text_written_without_a_closing_slash(
    written: str, regions: tuple[str, ...]
) -> None:
    assert make_config(f'[about]\nregions = "{written}"\n').about.regions == regions


def test_a_blank_regions_is_refused_naming_the_key_and_what_it_takes() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config('[about]\nregions = " "\n')
    assert str(refused.value) == (
        'about.regions is " ": it takes folders of the repository root separated by commas'
    )


def test_show_lists_the_regions_as_src_when_the_key_is_not_set() -> None:
    assert 'about.regions = "src"\n' in show_config(make_config(""))
