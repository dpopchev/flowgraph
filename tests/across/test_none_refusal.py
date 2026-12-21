"""A key of free text takes none as a refusal: none is how a key that is not set is shown."""

import pytest

from flowgraph.across.record_setting import set_setting, with_setting, without_setting
from flowgraph.record import ConfigError

pytestmark = pytest.mark.model

FREE_TEXT = (
    "development.gate",
    "development.lint",
    "delivery.install",
    "development.test_paths",
    "development.shared_paths",
    "archive.board",
    "tracker.area",
    "tracker.iteration",
    "tracker.organization",
    "tracker.project",
    "tracker.team",
    "tracker.token-file",
    "tracker.type-feature",
    "tracker.type-story",
    "tracker.type-bug",
    "tracker.type-spike",
    "tracker.type-upkeep",
    "tracker.type-risk",
    "tracker.tag-feature",
    "tracker.tag-story",
    "tracker.tag-bug",
    "tracker.tag-spike",
    "tracker.tag-upkeep",
    "tracker.tag-risk",
    "tracker.tag-blocked",
    "tracker.tag-new",
    "tracker.state-backlog",
    "tracker.state-in-progress",
    "tracker.state-completed",
    "tracker.state-removed",
    "tracker.state-backlog-also",
    "tracker.state-in-progress-also",
    "tracker.state-completed-also",
    "tracker.state-removed-also",
)


def refusal(key: str) -> str:
    """The line a key of free text refuses the value none with."""
    return (
        f'{key} is "none": none is how a key that is not set is shown;'
        f" fgraph config unset {key} clears it"
    )


@pytest.mark.parametrize("key", FREE_TEXT)
def test_the_value_none_is_refused_for_a_key_of_free_text_naming_the_unset(key: str) -> None:
    with pytest.raises(ConfigError) as error:
        with_setting({}, key, "none")
    assert str(error.value) == refusal(key)


def test_a_refused_none_leaves_the_settings_saved_unchanged() -> None:
    saved: list[object] = []
    with pytest.raises(ConfigError):
        set_setting("tracker.area", "none", lambda: {}, saved.append)
    assert saved == []


def test_the_value_none_is_set_for_the_tag_at_a_close_as_its_word() -> None:
    assert with_setting({}, "delivery.tag", "none") == {"delivery": {"tag": "none"}}


def test_a_text_with_none_inside_a_longer_value_is_set() -> None:
    assert with_setting({}, "development.gate", "make none") == {
        "development": {"gate": "make none"}
    }


def test_a_key_unset_is_left_out_of_the_settings() -> None:
    assert without_setting({"tracker": {"area": "north"}}, "tracker.area") == {}


def test_the_value_none_keeps_the_refusal_of_a_key_that_takes_a_count_of_days() -> None:
    with pytest.raises(ConfigError) as error:
        with_setting({}, "development.branch_max", "none")
    assert str(error.value) == (
        'development.branch_max is "none": it takes a whole number of days of 1 or more, as 1d'
    )
