"""The text of a config.toml: every key of the configuration, the unset ones commented out."""

import tomllib

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.config_file import ConfigFile
from flowgraph.record.config_text import PURPOSE, settings_text

pytestmark = pytest.mark.model

DEFAULTS = ConfigFile().model_dump(mode="json", by_alias=True)
KEYS = [(table, key, value) for table, keys in DEFAULTS.items() for key, value in keys.items()]
ALL = pytest.mark.parametrize(
    ("table", "key", "default"), KEYS, ids=[f"{table}.{key}" for table, key, _ in KEYS]
)
FIT = {"development": {"enabled": True}, "watch": {"buckets": "backlog"}}


def word(value: object) -> str:
    """The value as config show prints it: none, true, false, a number or a quoted text."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    return f'"{value}"' if isinstance(value, str) else str(value)


def lines_of(settings: dict[str, dict[str, object]]) -> list[str]:
    """The lines of the text that writes the settings."""
    return settings_text(settings).splitlines()


@ALL
def test_every_key_has_a_purpose(table: str, key: str, default: object) -> None:
    assert f"{table}.{key}" in PURPOSE


@ALL
def test_every_key_is_written_as_its_default_commented_out(
    table: str, key: str, default: object
) -> None:
    assert f"# {key} = {word(default)}" in lines_of({})


@ALL
def test_every_default_has_a_line_of_purpose_above_it(
    table: str, key: str, default: object
) -> None:
    lines = lines_of({})
    above = lines[lines.index(f"# {key} = {word(default)}") - 1]
    assert above.startswith("# ") and " = " not in above


def test_no_line_of_the_text_of_nothing_set_is_not_a_comment() -> None:
    assert [line for line in lines_of({}) if line and not line.startswith("#")] == []


def test_the_text_of_nothing_set_holds_the_configuration_of_no_file() -> None:
    assert make_config(settings_text({})) == make_config("")


class TestAKeySet:
    @pytest.fixture
    def lines(self) -> list[str]:
        return lines_of({"status": {"backlog": 3}})

    def test_its_table_is_uncommented(self, lines: list[str]) -> None:
        assert "[status]" in lines

    def test_it_is_uncommented_with_its_value(self, lines: list[str]) -> None:
        assert "backlog = 3" in lines

    def test_the_other_keys_of_its_table_stay_commented_out(self, lines: list[str]) -> None:
        assert "# completed = 5" in lines

    def test_the_other_tables_stay_commented_out(self, lines: list[str]) -> None:
        assert "# [git]" in lines


def test_the_text_read_back_is_the_settings() -> None:
    assert tomllib.loads(settings_text(FIT)) == FIT


def test_a_key_the_configuration_has_not_is_written_uncommented() -> None:
    assert "enable = true" in lines_of({"development": {"enable": True}})


def test_a_key_the_configuration_has_not_is_still_refused_naming_it() -> None:
    with pytest.raises(ConfigError, match=r"development\.enable"):
        make_config(settings_text({"development": {"enable": True}}))
