"""The unset command: it loads the settings whole, takes one key to its default, saves them."""

import pytest

from flowgraph.across.record_setting import unset_setting
from flowgraph.item.commands import Written
from flowgraph.record.config import CONFIG

pytestmark = pytest.mark.command

ENABLED = {"development": {"enabled": True}}


def test_an_unset_of_an_absent_key_says_it_under_a_commit_that_holds_the_config() -> None:
    done = unset_setting("development.gate", lambda: ENABLED, lambda _: None)
    assert done.written == Written(
        "unset development.gate = none\n",
        "chore: unset development.gate in the record",
        also=(CONFIG,),
    )
