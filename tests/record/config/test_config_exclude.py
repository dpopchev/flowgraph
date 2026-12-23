"""The key `about.exclude`: the paths no listing of fgraph about and no shortfall reads (S-0402).

It has no default: not set it is shown as none and excludes nothing.
"""

import pytest

from flowgraph.across.record_setting import show_config, unset_setting, with_setting
from flowgraph.record.config import ConfigError, Settings, make_config
from flowgraph.record.config_key import ABOUT_EXCLUDE
from flowgraph.record.config_text import settings_text

pytestmark = pytest.mark.edge


@pytest.mark.parametrize("text", ["", "[about]\n"], ids=["no-table", "no-key"])
def test_no_path_is_excluded_unless_the_file_names_them(text: str) -> None:
    assert make_config(text).about.exclude == ()


@pytest.mark.parametrize(
    ("written", "paths"),
    [
        ("src/shop/plumbing", ("src/shop/plumbing",)),
        ("src/shop/plumbing/, src/shop/invoice", ("src/shop/plumbing", "src/shop/invoice")),
    ],
    ids=["one", "several"],
)
def test_the_excluded_paths_are_the_comma_split_of_the_text_without_a_closing_slash(
    written: str, paths: tuple[str, ...]
) -> None:
    assert make_config(f'[about]\nexclude = "{written}"\n').about.exclude == paths


def test_show_lists_the_key_as_none_when_it_is_not_set() -> None:
    assert "about.exclude = none\n" in show_config(make_config(""))


def test_show_lists_the_paths_the_key_holds() -> None:
    text = settings_text(with_setting({}, ABOUT_EXCLUDE, "src/shop/plumbing"))
    assert 'about.exclude = "src/shop/plumbing"\n' in show_config(make_config(text))


def test_a_blank_value_is_refused_naming_the_key_and_what_it_takes() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config('[about]\nexclude = " "\n')
    assert str(refused.value) == (
        'about.exclude is " ": it takes paths from the repository root separated by commas'
    )


def test_the_word_none_is_refused_since_none_is_how_the_key_is_shown_when_not_set() -> None:
    with pytest.raises(ConfigError) as refused:
        with_setting({}, ABOUT_EXCLUDE, "none")
    assert str(refused.value) == (
        'about.exclude is "none": none is how a key that is not set is shown;'
        " fgraph config unset about.exclude clears it"
    )


def test_an_unset_takes_the_key_back_to_none() -> None:
    saved: list[Settings] = []
    done = unset_setting(ABOUT_EXCLUDE, lambda: {"about": {"exclude": "src/shop"}}, saved.append)
    assert (done.config.about.exclude, saved) == ((), [{}])
