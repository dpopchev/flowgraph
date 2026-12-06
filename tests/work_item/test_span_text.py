"""The time of a span written by its largest whole unit."""

from datetime import timedelta

import pytest

from flowgraph.work_item import span_text

pytestmark = pytest.mark.view


def test_days_from_a_day_on() -> None:
    assert span_text(timedelta(days=4, hours=7)) == "4d"


def test_hours_from_an_hour_on() -> None:
    assert span_text(timedelta(hours=5, minutes=30)) == "5h"


def test_minutes_below_an_hour() -> None:
    assert span_text(timedelta(minutes=12, seconds=40)) == "12m"


def test_zero_minutes_under_a_minute() -> None:
    assert span_text(timedelta(seconds=59)) == "0m"
