"""Who approves a release in `config.toml`: `[delivery] approver`, a word of two."""

import pytest

from flowgraph.across.record_setting import with_setting
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.layers import Approver

pytestmark = pytest.mark.edge

TAKES = "it takes agent or developer"


@pytest.mark.parametrize("text", ["", "[delivery]\n"], ids=["no-table", "no-key"])
def test_the_agent_approves_a_release_unless_the_delivery_approver_is_set(text: str) -> None:
    assert make_config(text).delivery.approver is Approver.AGENT


def test_a_delivery_approver_developer_is_held_as_written() -> None:
    config = make_config('[delivery]\napprover = "developer"\n')
    assert config.delivery.approver is Approver.DEVELOPER


@pytest.mark.parametrize("value", ['"sometimes"', '"human"', "true", "3"])
def test_an_approver_that_is_no_word_of_the_two_is_refused_naming_the_key(value: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f"[delivery]\napprover = {value}\n")
    assert str(error.value) == f"delivery.approver is {value}: {TAKES}"


def test_a_set_of_the_delivery_approver_keeps_the_other_keys_of_the_delivery() -> None:
    after = with_setting({"delivery": {"push": True}}, "delivery.approver", "developer")
    assert after == {"delivery": {"push": True, "approver": "developer"}}
