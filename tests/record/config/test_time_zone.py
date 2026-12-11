"""The key `time.zone` of the configuration: an IANA name read as a tzinfo, UTC when unset."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from flowgraph.record.config import ConfigError, make_config

pytestmark = pytest.mark.edge

TAKES = "it takes an IANA time zone name, as Europe/Sofia"
NOON = datetime(2026, 1, 1, 12, tzinfo=UTC)


def test_a_configuration_without_the_table_is_in_utc() -> None:
    assert make_config("").time.zone is UTC


def test_a_configuration_without_the_table_names_no_zone() -> None:
    assert make_config("").time.name is None


def test_europe_sofia_is_read_as_its_tzinfo() -> None:
    assert make_config('[time]\nzone = "Europe/Sofia"\n').time.zone == ZoneInfo("Europe/Sofia")


def test_europe_sofia_is_kept_as_written() -> None:
    assert make_config('[time]\nzone = "Europe/Sofia"\n').time.name == "Europe/Sofia"


def test_noon_in_utc_is_two_in_the_afternoon_in_sofia() -> None:
    zone = make_config('[time]\nzone = "Europe/Sofia"\n').time.zone
    assert NOON.astimezone(zone).hour == 14


@pytest.mark.parametrize("written", ["NOT-A-ZONE", "../x", ""])
def test_a_name_that_is_no_zone_is_refused(written: str) -> None:
    with pytest.raises(ConfigError) as error:
        make_config(f'[time]\nzone = "{written}"\n')
    assert str(error.value) == f'time.zone is "{written}": {TAKES}'
