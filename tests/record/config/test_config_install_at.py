"""When the install runs in `config.toml`: `[delivery] install_at`, a word of two."""

import pytest

from flowgraph.across.record_setting import with_setting
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.layers import InstallAt

pytestmark = pytest.mark.edge

TAKES = "it takes landing-and-release or release"


@pytest.mark.parametrize("text", ["", "[delivery]\n"], ids=["no-table", "no-key"])
def test_the_install_runs_at_each_landing_and_release_unless_install_at_is_set(text: str) -> None:
    assert make_config(text).delivery.install_at is InstallAt.LANDING_AND_RELEASE


def test_install_at_release_is_held_as_written() -> None:
    config = make_config('[delivery]\ninstall_at = "release"\n')
    assert config.delivery.install_at is InstallAt.RELEASE


@pytest.mark.parametrize("value", ['"sometimes"', '"landing"', "true", "3"])
def test_an_install_at_that_is_no_word_of_the_two_is_refused_naming_the_key(value: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f"[delivery]\ninstall_at = {value}\n")
    assert str(error.value) == f"delivery.install_at is {value}: {TAKES}"


def test_a_set_of_install_at_keeps_the_other_keys_of_the_delivery() -> None:
    after = with_setting({"delivery": {"push": True}}, "delivery.install_at", "release")
    assert after == {"delivery": {"push": True, "install_at": "release"}}
