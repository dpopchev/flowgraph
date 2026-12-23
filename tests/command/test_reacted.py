"""The reactions to a write: a completion completes its Feature or starts its next work item.

The start of a Feature starts its first work item; the removal of a Feature removes its work
items in Backlog; a closing answered no files its Bug.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Never

import pytest

from flowgraph.command.react import react
from flowgraph.criterion import Reply, make_commit, make_scenario
from flowgraph.development.scope import OutOfScopeError
from flowgraph.feature import FeatureState, completed_feature, make_feature, started_feature
from flowgraph.item.commands import ToBranch, Written
from flowgraph.item.happened import (
    ClosingAnsweredNo,
    FeatureRemoved,
    FeatureStarted,
    FeatureUnblocked,
    WorkItemCompleted,
)
from flowgraph.parent import STANDALONE, FeatureId, Parent, make_feature_id
from flowgraph.record import make_config
from flowgraph.store.queue import make_queue
from flowgraph.store.store import FeatureStore, Store
from flowgraph.story import STORY, make_story_id
from flowgraph.task import make_task, make_task_id
from flowgraph.work_item import (
    CompletedWorkItem,
    WorkItem,
    WorkItemState,
    append_task,
    blocked_work_item,
    completed_work_item,
    make_work_item,
    removed_work_item,
    started_work_item,
    verified_work_item,
    with_completed_task,
    with_started_task,
    work_item_row,
)
from flowgraph.work_item.agent import NO_AGENT, Agent
from flowgraph.work_item.handed import handed_started_work_item
from flowgraph.work_item.slug import make_slug

pytestmark = pytest.mark.command

DAY = {number: datetime(2026, 1, number, tzinfo=UTC) for number in range(1, 9)}
NOW = datetime(2026, 2, 1, 9, 0, 0, tzinfo=UTC)
COMMIT = make_commit("abc1234")
F1 = make_feature_id(1)
S3 = make_story_id(3)
FEATURE = make_feature(F1, "a feature title", ["a criterion"], "", DAY[1])
STARTED = started_feature(FEATURE, DAY[5])
UNLIMITED = make_config("")
COMPLETED_ALONE = "completed S-0002 at abc1234\n"
COMPLETE_MESSAGE = "chore: complete S-0002 in the record"


def never(*_: object) -> Never:
    """A read or a write of the record that a reaction never asks for."""
    raise AssertionError("a reaction reads the rows, the queue, the work items and the Feature")


def story(number: int, parent: Parent = F1, *, tasks: int = 1) -> WorkItem:
    """The Story of that number in Backlog, added on the day of its number, with that many Tasks."""
    criterion = make_scenario("a state", "an action", "another")
    item = make_work_item(
        make_story_id(number), f"title {number}", criterion, "", DAY[number], parent
    )
    for _ in range(tasks):
        task = make_task(make_task_id(number), "a task title", "an output", "", DAY[number])
        item = append_task(item, task)
    return item


def done(number: int = 2, parent: Parent = F1) -> CompletedWorkItem:
    """The Story of that number, its one Task completed, completed now in the commit."""
    on = DAY[number + 1]
    begun = with_started_task(
        started_work_item(story(number, parent), on), make_task_id(number), on
    )
    ready = with_completed_task(begun, make_task_id(number), on, COMMIT)
    return completed_work_item(ready, NOW, COMMIT)


def removed(number: int) -> WorkItemState:
    """The Story of that number, removed from the Backlog."""
    return removed_work_item(story(number), "a reason", DAY[number + 1])


def store(
    items: Sequence[WorkItemState],
    saved_features: list[FeatureState],
    restores: list[None],
    *,
    refuse_feature: bool = False,
    saved_items: list[WorkItemState] | None = None,
    refuse_item: bool = False,
) -> Store:
    """The store of a record holding those Stories and the started Feature.

    It reads back what it saved, notes the Features saved and each restore of its files; the
    save of the Feature is refused when asked, as on the branch of a work item.
    """
    held = {item.id: item for item in items}
    features: dict[FeatureId, FeatureState] = {F1: STARTED}

    def save_work_item(item: WorkItemState) -> None:
        if refuse_item:
            raise OutOfScopeError("the work item is not written here")
        held[item.id] = item
        if saved_items is not None:
            saved_items.append(item)

    def save_feature(saved_feature: FeatureState) -> None:
        if refuse_feature:
            raise OutOfScopeError("F-0001 is not written here")
        features[saved_feature.id] = saved_feature
        saved_features.append(saved_feature)

    return Store(
        find_work_item_rows=lambda kind: (
            [work_item_row(item) for item in held.values()] if kind == STORY else []
        ),
        load_work_item=held.__getitem__,
        find_work_item_detail=never,
        find_task_ids=never,
        save_work_item=save_work_item,
        load_queue=lambda: make_queue([]),
        save_queue=never,
        find_changed_files=never,
        restore_files=lambda: restores.append(None),
        features=FeatureStore(features.__getitem__, save_feature, lambda: ["F-0001"]),
    )


def completion(item: CompletedWorkItem) -> Written:
    """What the completion of that work item says, as the move returns it."""
    return Written(COMPLETED_ALONE, COMPLETE_MESSAGE, happened=(WorkItemCompleted(item),))


def unblocked() -> Written:
    """What the unblock of F-0001 says, as the move returns it."""
    return Written(
        "unblocked F-0001\n",
        "chore: unblock F-0001 in the record",
        happened=(FeatureUnblocked(F1),),
    )


def react_on_stories(
    items: Sequence[WorkItemState],
    written: Written,
    *,
    saved_features: list[FeatureState] | None = None,
    restores: list[None] | None = None,
    refuse_feature: bool = False,
    saved_items: list[WorkItemState] | None = None,
    refuse_item: bool = False,
) -> Written:
    """React to the write on a record of those Stories; what the write then says."""
    features = [] if saved_features is None else saved_features
    restored = [] if restores is None else restores
    held = store(
        items,
        features,
        restored,
        refuse_feature=refuse_feature,
        saved_items=saved_items,
        refuse_item=refuse_item,
    )
    return react(written, held, lambda: NOW, UNLIMITED)


def test_the_last_work_item_of_a_feature_names_the_feature_completed_after_it() -> None:
    written = react_on_stories([done(), removed(1)], completion(done()))
    assert written.out == f"{COMPLETED_ALONE}completed F-0001 at abc1234\n"


def test_the_message_of_the_last_work_item_names_its_feature_beside_it() -> None:
    written = react_on_stories([done(), removed(1)], completion(done()))
    assert written.message == "chore: complete S-0002 and F-0001 in the record"


def test_the_last_work_item_of_a_feature_says_the_write_completes_it() -> None:
    written = react_on_stories([done(), removed(1)], completion(done()))
    assert written.completes == F1


def test_the_feature_is_saved_completed_at_the_time_and_in_the_commit_of_its_last_one() -> None:
    saved_features: list[FeatureState] = []
    react_on_stories([done(), removed(1)], completion(done()), saved_features=saved_features)
    assert saved_features == [completed_feature(STARTED, done().completed, done().commit)]


def test_a_refused_save_of_the_feature_is_raised() -> None:
    with pytest.raises(OutOfScopeError):
        react_on_stories([done(), removed(1)], completion(done()), refuse_feature=True)


def test_a_refused_save_of_the_feature_puts_the_files_back_once() -> None:
    restores: list[None] = []
    with pytest.raises(OutOfScopeError):
        react_on_stories(
            [done(), removed(1)], completion(done()), restores=restores, refuse_feature=True
        )
    assert len(restores) == 1


def test_a_next_work_item_in_backlog_is_named_started_after_the_completion() -> None:
    written = react_on_stories([done(), story(3)], completion(done()))
    assert written.out == f"{COMPLETED_ALONE}started S-0003\n"


def test_the_message_names_the_completion_and_the_start() -> None:
    written = react_on_stories([done(), story(3)], completion(done()))
    assert written.message == "chore: complete S-0002 and start S-0003 in the record"


def test_it_names_the_branch_of_the_next_work_item_by_the_slug_of_its_title() -> None:
    written = react_on_stories([done(), story(3)], completion(done()))
    assert written.branch == ToBranch(S3, make_slug("title-3"))


def test_a_next_work_item_without_a_task_is_named_not_started_with_why() -> None:
    written = react_on_stories([done(), story(3, tasks=0)], completion(done()))
    assert written.out == f"{COMPLETED_ALONE}not started: S-0003 has no Task to start with\n"


def test_a_next_work_item_not_started_leaves_the_message_of_the_completion() -> None:
    written = react_on_stories([done(), story(3, tasks=0)], completion(done()))
    assert written.message == COMPLETE_MESSAGE


def test_a_work_item_standing_alone_leaves_the_write_as_it_is() -> None:
    alone = done(parent=STANDALONE)
    written = completion(alone)
    assert react_on_stories([alone, story(3)], written) == written


def test_a_next_work_item_in_backlog_is_named_started_after_the_unblock() -> None:
    written = react_on_stories([story(2)], unblocked())
    assert written.out == "unblocked F-0001\nstarted S-0002\n"


def test_the_message_names_the_unblock_and_the_start() -> None:
    written = react_on_stories([story(2)], unblocked())
    assert written.message == "chore: unblock F-0001 and start S-0002 in the record"


def test_a_work_item_of_the_feature_in_progress_leaves_the_unblock_as_it_is() -> None:
    begun = started_work_item(story(1), DAY[2])
    blocked = blocked_work_item(begun, "no key", "developer", DAY[3])
    written = unblocked()
    assert react_on_stories([blocked, story(2)], written) == written


def test_a_next_work_item_without_a_task_is_named_not_started_after_the_unblock() -> None:
    written = react_on_stories([story(2, tasks=0)], unblocked())
    assert written.out == "unblocked F-0001\nnot started: S-0002 has no Task to start with\n"


def test_a_next_work_item_not_started_leaves_the_message_of_the_unblock() -> None:
    written = react_on_stories([story(2, tasks=0)], unblocked())
    assert written.message == "chore: unblock F-0001 in the record"


def test_a_write_with_nothing_happened_is_returned_as_it_is() -> None:
    written = Written(COMPLETED_ALONE, COMPLETE_MESSAGE)
    assert react_on_stories([done(), story(3)], written) == written


def feature_start(agent: Agent | None = None) -> Written:
    """What the start of F-0001 with S-0003 says, as the move returns it, handed to that agent."""
    handed = NO_AGENT if agent is None else agent
    return Written(
        "started F-0001 with S-0003\n",
        "chore: start F-0001 in the record",
        ToBranch(S3, make_slug("title-3")),
        happened=(FeatureStarted(F1, S3, DAY[7], handed),),
    )


def test_a_feature_started_saves_its_first_work_item_started_at_its_time() -> None:
    saved_items: list[WorkItemState] = []
    react_on_stories([story(3)], feature_start(), saved_items=saved_items)
    assert saved_items == [started_work_item(story(3), DAY[7])]


def test_the_first_work_item_is_handed_to_the_agent_the_start_names() -> None:
    saved_items: list[WorkItemState] = []
    react_on_stories([story(3)], feature_start(Agent("sonnet-a1")), saved_items=saved_items)
    assert saved_items == [
        handed_started_work_item(started_work_item(story(3), DAY[7]), Agent("sonnet-a1"))
    ]


def test_a_feature_started_leaves_the_write_as_it_is() -> None:
    assert react_on_stories([story(3)], feature_start()) == feature_start()


def feature_removal() -> Written:
    """What the removal of F-0001 says, as the move returns it."""
    return Written(
        "removed F-0001\n",
        "chore: remove F-0001 in the record",
        happened=(FeatureRemoved(F1, "filed by mistake", DAY[7], False),),
    )


def test_a_feature_removed_saves_each_work_item_of_it_in_backlog_removed_with_it() -> None:
    saved_items: list[WorkItemState] = []
    react_on_stories(
        [story(1), story(3), story(4, STANDALONE)], feature_removal(), saved_items=saved_items
    )
    assert saved_items == [
        removed_work_item(story(1), "filed by mistake", DAY[7]),
        removed_work_item(story(3), "filed by mistake", DAY[7]),
    ]


def test_a_work_item_of_a_removed_feature_removed_before_is_not_saved_again() -> None:
    saved_items: list[WorkItemState] = []
    react_on_stories([removed(1), story(3)], feature_removal(), saved_items=saved_items)
    assert saved_items == [removed_work_item(story(3), "filed by mistake", DAY[7])]


def test_a_feature_removed_leaves_the_write_as_it_is() -> None:
    assert react_on_stories([story(1), story(3)], feature_removal()) == feature_removal()


ANSWER = "status listed no reason"


def answered_no() -> Written:
    """What a no on S-0002 says, as the move returns it."""
    answered = verified_work_item(done(parent=STANDALONE), ANSWER, DAY[7], Reply.NO)
    return Written(
        "verified S-0002 no\n",
        "chore: verify S-0002 no in the record",
        happened=(ClosingAnsweredNo(answered, ANSWER, DAY[7]),),
    )


def test_a_closing_answered_no_names_the_bug_it_adds_after_the_answer() -> None:
    written = react_on_stories([done(parent=STANDALONE)], answered_no())
    assert written.out == "verified S-0002 no\nadded B-0001 amending S-0002\n"


def test_the_message_names_the_answer_no_and_the_bug_added() -> None:
    written = react_on_stories([done(parent=STANDALONE)], answered_no())
    assert written.message == "chore: verify S-0002 no and add B-0001 in the record"


def test_the_bug_added_amends_the_work_item_answered_no() -> None:
    saved_items: list[WorkItemState] = []
    react_on_stories([done(parent=STANDALONE)], answered_no(), saved_items=saved_items)
    assert saved_items[0].relations.amends == done().id
