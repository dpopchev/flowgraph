"""The plan of the counterparts: one line per Feature and work item, its id first."""

import pytest

from flowgraph.record.config import TRACKER_NAME, ConfigError, make_config
from flowgraph.tracker.plan import PlanRow, plan_text

pytestmark = pytest.mark.model

ROWS = [
    PlanRow("S-0001", "story", "backlog"),
    PlanRow("F-0001", "feature", "backlog"),
    PlanRow("B-0001", "bug", "removed"),
]


def test_a_tracker_named_plans_the_features_first_then_the_work_items_by_id() -> None:
    tracker = make_config('[tracker]\nname = "azure-devops"\n').tracker
    assert plan_text(ROWS, tracker) == "F-0001\nB-0001\nS-0001\n"


def test_no_tracker_set_is_refused_naming_the_key_to_set() -> None:
    with pytest.raises(ConfigError, match=TRACKER_NAME):
        plan_text(ROWS, make_config("").tracker)


def test_a_tracker_other_than_azure_devops_is_refused_with_what_the_key_takes() -> None:
    with pytest.raises(ConfigError, match=r"tracker\.name is \"jira\": it takes azure-devops"):
        make_config('[tracker]\nname = "jira"\n')
