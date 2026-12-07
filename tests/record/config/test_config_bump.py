"""The bump of a release in `config.toml`: `[delivery] bump`, a command line that holds {version}."""

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.layers import NOT_BUMPED, BumpedBy

pytestmark = pytest.mark.edge

COMMAND = "make bump VERSION={version}"
TAKES = "it takes a command line that holds {version}"


@pytest.mark.parametrize("text", ["", "[delivery]\n"], ids=["no-table", "no-key"])
def test_a_release_is_not_bumped_unless_bump_is_set(text: str) -> None:
    assert make_config(text).delivery.bump == NOT_BUMPED


def test_bump_set_is_the_command_line_a_release_runs() -> None:
    assert make_config(f'[delivery]\nbump = "{COMMAND}"\n').delivery.bump == BumpedBy(COMMAND)


@pytest.mark.parametrize(
    "value",
    ['"make bump"', '""', '"  "', "3", "true"],
    ids=["no-version", "empty", "blank", "number", "true"],
)
def test_a_bump_that_is_no_command_with_a_version_is_refused_naming_the_key(value: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f"[delivery]\nbump = {value}\n")
    assert str(error.value) == f"delivery.bump is {value}: {TAKES}"
