"""The start of a Feature with its first work item, and of a work item under a Feature."""

import pytest

from flowgraph.command.start import (
    FeatureNotStartedError,
    NoWorkItemError,
    check_planned,
    check_start_under_feature,
    start_feature_item,
)
from flowgraph.development.driver import NoComplexityError
from flowgraph.development.limits import LimitError
from flowgraph.development.parallel import ParallelError
from flowgraph.development.scope import OutOfScopeError
from flowgraph.feature import (
    FeatureNotFoundError,
    FeatureState,
    started_feature,
)
from flowgraph.item.commands import ToBranch, Written
from flowgraph.item.happened import FeatureStarted
from flowgraph.parent import STANDALONE
from flowgraph.record import Config
from flowgraph.store.queue import make_queue
from flowgraph.store.store import Store
from flowgraph.task import (
    CompletedAlreadyError,
    NoTaskError,
    StartedAlreadyError,
)
from flowgraph.work_item import (
    WorkItemState,
    blocked_work_item,
    started_work_item,
)
from flowgraph.work_item.agent import NO_AGENT
from flowgraph.work_item.slug import make_slug
from tests.command.start_setup import (
    AGENT_OFF,
    COMPLETED,
    DAY,
    DEVELOPED,
    DRIVEN_BY_AN_AGENT,
    F1,
    FEATURE,
    NOW,
    ONE_AT_ONCE,
    ONE_STARTED,
    S1,
    S2,
    S3,
    STARTED,
    UNLIMITED,
    Saved,
    completed,
    never,
    start,
    started,
    store,
    story,
)

pytestmark = pytest.mark.command


def test_a_feature_started_says_its_first_work_item_and_names_the_branch_of_that_one() -> None:
    written, _ = start([story(1), story(2)])
    assert written == Written(
        "started F-0001 with S-0001\n",
        "chore: start F-0001 in the record",
        ToBranch(S1, make_slug("title-1")),
        happened=(FeatureStarted(F1, S1, NOW, NO_AGENT),),
    )


def test_a_refused_save_of_the_first_work_item_puts_every_file_back_once() -> None:
    restores: list[None] = []
    with pytest.raises(OutOfScopeError):
        start([story(1), story(2)], refuse_item=True, restores=restores)
    assert restores == [None]


def test_a_feature_started_is_saved_started_now() -> None:
    _, saved = start([story(1), story(2)])
    assert saved.features == [started_feature(FEATURE, NOW)]


def test_the_first_work_item_of_a_feature_started_is_saved_started_now_and_no_other() -> None:
    _, saved = start([story(1), story(2)])
    assert saved.items == [started_work_item(story(1), NOW)]


def test_the_first_work_item_is_the_first_in_backlog_in_the_order_of_the_queue() -> None:
    written, _ = start([story(1), story(2), story(3)], queue=make_queue([S3, S1, S2]))
    assert written.out == "started F-0001 with S-0003\n"


def test_a_feature_that_holds_completed_work_items_starts_with_the_next_in_backlog() -> None:
    written, _ = start([completed(1), story(2), story(3)])
    assert written.out == "started F-0001 with S-0002\n"


def test_a_work_item_standing_alone_is_not_the_first_of_a_feature() -> None:
    written, _ = start([story(1, STANDALONE), story(2)])
    assert written.out == "started F-0001 with S-0002\n"


def test_a_slug_given_names_the_branch_of_the_first_work_item() -> None:
    written, _ = start([story(1)], slug="a-slug")
    assert written.branch == ToBranch(S1, make_slug("a-slug"))


def test_a_feature_started_beside_fewer_started_than_parallel_starts() -> None:
    written, _ = start([story(1), completed(2, STANDALONE)], config=ONE_AT_ONCE)
    assert written.out == "started F-0001 with S-0001\n"


REFUSED = [
    ([], FEATURE, UNLIMITED, NoWorkItemError, "F-0001 has no work item in Backlog to start with"),
    (
        [completed(1), story(2, STANDALONE)],
        FEATURE,
        UNLIMITED,
        NoWorkItemError,
        "F-0001 has no work item in Backlog to start with",
    ),
    (
        [story(1, tasks=0), story(2)],
        FEATURE,
        UNLIMITED,
        NoTaskError,
        "F-0001 cannot start: S-0001 has no Task to start with",
    ),
    (
        [story(1, tasks=0), story(2)],
        FEATURE,
        DEVELOPED,
        NoTaskError,
        "F-0001 cannot start: S-0001 has no Task to start with",
    ),
    (
        [story(1, complexity="low"), story(2)],
        FEATURE,
        DRIVEN_BY_AN_AGENT,
        NoComplexityError,
        "F-0001 cannot start: S-0002 has no complexity to start with: "
        "set it with fgraph amend S-0002 --complexity low, medium or high",
    ),
    (
        [story(1), story(2)],
        FEATURE,
        DRIVEN_BY_AN_AGENT,
        NoComplexityError,
        "F-0001 cannot start: S-0001 has no complexity to start with: "
        "set it with fgraph amend S-0001 --complexity low, medium or high",
    ),
    (
        [story(1, tasks=0, complexity="low"), story(2, complexity="low")],
        FEATURE,
        DRIVEN_BY_AN_AGENT,
        NoTaskError,
        "F-0001 cannot start: S-0001 has no Task to start with",
    ),
    ([story(1)], STARTED, UNLIMITED, StartedAlreadyError, "F-0001 is started already"),
    ([story(1)], COMPLETED, UNLIMITED, CompletedAlreadyError, "F-0001 is completed already"),
    (
        [story(1), started(2, STANDALONE)],
        FEATURE,
        ONE_AT_ONCE,
        ParallelError,
        r"F-0001 cannot start: development\.parallel = 1, started already: S-0002",
    ),
    (
        [story(1), started(2, STANDALONE)],
        FEATURE,
        ONE_STARTED,
        LimitError,
        r"F-0001 cannot start: limits\.started = 1, started already: S-0002",
    ),
]
REFUSALS = [
    "no-work-item",
    "no-work-item-in-backlog",
    "first-work-item-without-a-task",
    "second-work-item-without-a-task-with-the-development-on",
    "second-work-item-without-a-complexity-driven-by-an-agent",
    "neither-work-item-with-a-complexity-driven-by-an-agent",
    "first-without-a-complexity-second-without-a-task-driven-by-an-agent",
    "started-already",
    "completed-already",
    "beside-as-many-started-as-parallel",
    "beside-as-many-started-as-limits-started",
]


@pytest.mark.parametrize(("items", "feature", "config", "error", "message"), REFUSED, ids=REFUSALS)
def test_a_feature_start_refused_names_why(
    items: list[WorkItemState],
    feature: FeatureState,
    config: Config,
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=rf"^{message}$"):
        start(items, feature, config=config)


@pytest.mark.parametrize(("items", "feature", "config", "error", "message"), REFUSED, ids=REFUSALS)
def test_a_feature_start_refused_saves_nothing(
    items: list[WorkItemState],
    feature: FeatureState,
    config: Config,
    error: type[Exception],
    message: str,
) -> None:
    saved = Saved()
    with pytest.raises(error):
        start_feature_item("F-0001", None, store(items, feature, saved=saved), lambda: NOW, config)
    assert (saved.features, saved.items) == ([], [])


def test_a_feature_whose_second_work_item_has_no_task_starts_with_the_development_off() -> None:
    written, _ = start([story(1), story(2, tasks=0)])
    assert written.out == "started F-0001 with S-0001\n"


def test_a_feature_whose_work_items_in_backlog_each_hold_a_complexity_starts() -> None:
    items = [story(1, complexity="low"), story(2, complexity="high")]
    written, _ = start(items, config=DRIVEN_BY_AN_AGENT)
    assert written.out == "started F-0001 with S-0001\n"


def test_a_completed_work_item_with_no_complexity_is_not_asked_for_one() -> None:
    items = [completed(1), story(2, complexity="medium")]
    written, _ = start(items, config=DRIVEN_BY_AN_AGENT)
    assert written.out == "started F-0001 with S-0002\n"


@pytest.mark.parametrize(
    "config", [DEVELOPED, AGENT_OFF], ids=["driver-left-out", "development-off"]
)
def test_a_feature_whose_work_items_hold_no_complexity_starts_unless_an_agent_drives(
    config: Config,
) -> None:
    written, _ = start([story(1), story(2)], config=config)
    assert written.out == "started F-0001 with S-0001\n"


def test_a_feature_the_record_does_not_hold_is_not_started() -> None:
    with pytest.raises(FeatureNotFoundError, match=r"^no Feature F-0009 in the record$"):
        start([story(1)], named="F-0009")


def test_a_work_item_started_before_its_feature_is_refused_naming_the_feature() -> None:
    with pytest.raises(
        FeatureNotStartedError,
        match=r"^S-0001 cannot start: F-0001 is not started: fgraph start F-0001 starts it$",
    ):
        check_start_under_feature("S-0001", store([story(1), story(2)]))


def test_a_work_item_started_beside_a_started_one_of_its_feature_passes() -> None:
    assert check_start_under_feature("S-0002", store([started(1), story(2)], STARTED)) is None


def test_a_work_item_started_under_a_completed_feature_is_refused_naming_the_feature() -> None:
    with pytest.raises(
        CompletedAlreadyError, match=r"^S-0002 cannot start: F-0001 is completed already$"
    ):
        check_start_under_feature("S-0002", store([completed(1), story(2)], COMPLETED))


def test_a_work_item_of_a_started_feature_with_none_started_passes() -> None:
    assert check_start_under_feature("S-0002", store([completed(1), story(2)], STARTED)) is None


def test_a_work_item_started_beside_a_started_one_standing_alone_passes() -> None:
    items = [started(1, STANDALONE), story(2)]
    assert check_start_under_feature("S-0002", store(items, STARTED)) is None


def test_a_work_item_standing_alone_passes() -> None:
    assert check_start_under_feature("S-0001", store([story(1, STANDALONE)])) is None


@pytest.mark.parametrize(
    ("item", "items"),
    [
        ("S-0001", [started(1)]),
        ("S-0001", [blocked_work_item(started(1), "no key", "developer", DAY[3])]),
        ("S-0001", [completed(1)]),
    ],
    ids=["started", "blocked", "completed"],
)
def test_a_work_item_not_in_backlog_under_a_feature_never_started_passes_to_the_start(
    item: str, items: list[WorkItemState]
) -> None:
    assert check_start_under_feature(item, store(items)) is None


@pytest.mark.parametrize("item", ["T-0001", "F-0001", "no-id"], ids=["task", "feature", "no-id"])
def test_what_is_no_work_item_passes_without_a_read_of_the_record(item: str) -> None:
    unread = Store(
        find_work_item_rows=never,
        load_work_item=never,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=never,
        load_queue=never,
        save_queue=never,
        find_changed_files=never,
        restore_files=never,
    )
    assert check_start_under_feature(item, unread) is None


def test_a_feature_planned_whole_passes_with_a_complexity() -> None:
    items = [story(1, complexity="low"), story(2, complexity="high")]
    assert check_planned(F1, store(items), complexity=True) is None


@pytest.mark.parametrize("complexity", [True, False], ids=["complexity", "no-complexity"])
def test_a_first_story_with_no_task_is_refused_planned_naming_it(complexity: bool) -> None:
    items = [story(1, tasks=0, complexity="low"), story(2, complexity="low")]
    with pytest.raises(
        NoTaskError, match=r"^F-0001 cannot start: S-0001 has no Task to start with$"
    ):
        check_planned(F1, store(items), complexity=complexity)


def test_a_second_story_with_a_task_and_no_complexity_is_refused_planned_naming_it() -> None:
    items = [story(1, complexity="low"), story(2)]
    with pytest.raises(
        NoComplexityError,
        match=r"^F-0001 cannot start: S-0002 has no complexity to start with: "
        r"set it with fgraph amend S-0002 --complexity low, medium or high$",
    ):
        check_planned(F1, store(items), complexity=True)


def test_the_same_record_planned_passes_with_no_complexity_asked() -> None:
    items = [story(1, complexity="low"), story(2)]
    assert check_planned(F1, store(items), complexity=False) is None


def test_a_first_story_with_no_complexity_and_a_second_with_no_task_planned_names_the_rating() -> (
    None
):
    items = [story(1), story(2, tasks=0)]
    with pytest.raises(NoComplexityError, match=r"^F-0001 cannot start: S-0001 has no complexity"):
        check_planned(F1, store(items), complexity=True)


def test_the_work_item_planned_named_is_the_first_in_the_queue_order() -> None:
    items = [
        story(1, complexity="low"),
        story(2, complexity="low"),
        story(3, tasks=0, complexity="low"),
    ]
    with pytest.raises(
        NoTaskError, match=r"^F-0001 cannot start: S-0003 has no Task to start with$"
    ):
        check_planned(F1, store(items, queue=make_queue([S3, S1, S2])), complexity=True)


def test_a_completed_story_with_no_complexity_planned_passes_beside_a_rated_one() -> None:
    items = [completed(1), story(2, complexity="medium")]
    assert check_planned(F1, store(items), complexity=True) is None
