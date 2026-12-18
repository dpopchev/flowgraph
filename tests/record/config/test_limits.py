"""The limits of work in progress: `[limits]` of the configuration."""

import pytest

from flowgraph.across.record_setting import with_setting
from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.layers import UNLIMITED, Parallel

pytestmark = pytest.mark.edge


def test_a_configuration_with_no_table_holds_three_for_started() -> None:
    assert make_config("").limits.started == Parallel(3)


def test_a_configuration_with_no_table_holds_no_limit_for_agent() -> None:
    assert make_config("").limits.agent == UNLIMITED


def test_started_is_read_as_a_count() -> None:
    assert make_config("[limits]\nstarted = 2\n").limits.started == Parallel(2)


def test_agent_is_read_as_a_count() -> None:
    assert make_config("[limits]\nagent = 3\n").limits.agent == Parallel(3)


def test_a_started_of_zero_is_refused_naming_the_key() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config("[limits]\nstarted = 0\n")
    assert str(refused.value) == (
        "limits.started is 0: it takes a whole number of 1 or more, or all"
    )


def test_a_started_written_as_a_text_is_refused_naming_the_key() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config("[limits]\nstarted = '2'\n")
    assert str(refused.value).startswith("limits.started is ")


def test_a_key_the_table_does_not_have_is_refused() -> None:
    with pytest.raises(ConfigError) as refused:
        make_config("[limits]\nblocked = 1\n")
    assert str(refused.value) == "limits.blocked is no key of the configuration"


def test_a_set_of_agent_writes_a_count_in_its_table() -> None:
    assert with_setting({}, "limits.agent", "2") == {"limits": {"agent": 2}}
