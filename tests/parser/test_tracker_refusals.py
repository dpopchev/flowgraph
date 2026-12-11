"""The tracker refusals are usage refusals of the parser: listed in REFUSED, none a ConfigError."""

import pytest

from flowgraph.parser.refusals import REFUSED
from flowgraph.record.config import ConfigError
from flowgraph.tracker.port import PolicyRefusedError, TokenRefusedError, TrackerError
from flowgraph.tracker.token import TokenMissingError

pytestmark = pytest.mark.edge


def test_tracker_error_is_listed_in_refused() -> None:
    assert TrackerError in REFUSED


def test_token_missing_error_is_listed_in_refused() -> None:
    assert TokenMissingError in REFUSED


@pytest.mark.parametrize(
    "kind",
    [TrackerError, TokenMissingError, TokenRefusedError, PolicyRefusedError],
    ids=["tracker", "token-missing", "token-refused", "policy-refused"],
)
def test_tracker_refusal_is_no_config_error(kind: type[Exception]) -> None:
    assert not issubclass(kind, ConfigError)
