"""The install of a delivery in `config.toml`: `[delivery] install`, a command line."""

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.layers import NOT_INSTALLED, InstalledBy

pytestmark = pytest.mark.edge

COMMAND = "make install"
TAKES = "it takes a command line"


@pytest.mark.parametrize("text", ["", "[delivery]\n"], ids=["no-table", "no-key"])
def test_a_delivery_is_not_installed_unless_install_is_set(text: str) -> None:
    assert make_config(text).delivery.install == NOT_INSTALLED


def test_install_set_is_the_command_line_a_delivery_runs() -> None:
    assert make_config(f'[delivery]\ninstall = "{COMMAND}"\n').delivery.install == InstalledBy(
        COMMAND
    )


@pytest.mark.parametrize(
    "value",
    ['""', '"  "', "3", "true"],
    ids=["empty", "blank", "number", "true"],
)
def test_an_install_that_is_no_command_line_is_refused_naming_the_key(value: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f"[delivery]\ninstall = {value}\n")
    assert str(error.value) == f"delivery.install is {value}: {TAKES}"
