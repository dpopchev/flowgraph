"""The plan of the counterparts: one line per Feature and work item, its id first."""

import pytest

from flowgraph.record.config import ConfigError, make_config
from flowgraph.record.config_key import TRACKER_NAME
from flowgraph.tracker.plan import PlanRow, plan_text

pytestmark = pytest.mark.model

ROWS = [
    PlanRow("S-0001", "story", "in-progress"),
    PlanRow("F-0001", "feature", "backlog"),
    PlanRow("B-0001", "bug", "removed"),
]


NAMED = '[tracker]\nname = "azure-devops"\n'
STATES = (
    '"state-backlog" = "To Do"\n"state-in-progress" = "Doing"\n'
    '"state-completed" = "Done"\n"state-removed" = "Removed"\n'
)
TYPES = '"type-feature" = "Epic"\n"type-story" = "Issue"\n"type-bug" = "Bug"\n'


def test_the_plan_lists_the_features_first_then_the_work_items_by_id_with_their_types() -> None:
    tracker = make_config(NAMED + TYPES + STATES).tracker
    assert plan_text(ROWS, tracker) == (
        "F-0001\tEpic\tTo Do\t-\t-\t-\n"
        "B-0001\tBug\tRemoved\t-\t-\t-\n"
        "S-0001\tIssue\tDoing\t-\t-\t-\n"
    )


def test_a_kind_with_no_type_is_refused_naming_its_key() -> None:
    tracker = make_config(NAMED + '"type-feature" = "Epic"\n' + STATES).tracker
    with pytest.raises(ConfigError, match=r"tracker\.type-bug"):
        plan_text(ROWS, tracker)


def test_no_tracker_set_is_refused_naming_the_key_to_set() -> None:
    with pytest.raises(ConfigError, match=TRACKER_NAME):
        plan_text(ROWS, make_config("").tracker)


def test_a_tracker_other_than_azure_devops_is_refused_with_what_the_key_takes() -> None:
    with pytest.raises(ConfigError, match=r"tracker\.name is \"jira\": it takes azure-devops"):
        make_config('[tracker]\nname = "jira"\n')


def test_a_bucket_with_no_state_is_refused_naming_its_key() -> None:
    tracker = make_config(
        NAMED + TYPES + '"state-backlog" = "To Do"\n"state-removed" = "Removed"\n'
    ).tracker
    with pytest.raises(ConfigError, match=r"tracker\.state-in-progress"):
        plan_text(ROWS, tracker)


def test_a_tag_set_for_a_kind_is_the_fourth_column_and_an_unset_one_is_a_dash() -> None:
    tracker = make_config(NAMED + TYPES + STATES + '"tag-story" = "story"\n').tracker
    assert plan_text(ROWS, tracker) == (
        "F-0001\tEpic\tTo Do\t-\t-\t-\n"
        "B-0001\tBug\tRemoved\t-\t-\t-\n"
        "S-0001\tIssue\tDoing\tstory\t-\t-\n"
    )


def test_the_area_and_the_iteration_are_the_last_columns_of_every_line() -> None:
    tracker = make_config(
        NAMED + TYPES + STATES + '"area" = "Proj"\n"iteration" = "Sprint 1"\n'
    ).tracker
    assert plan_text(ROWS[:1], tracker) == "S-0001\tIssue\tDoing\t-\tProj\tSprint 1\n"
