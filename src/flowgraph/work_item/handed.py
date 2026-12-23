"""The hand of a started work item to an agent, and the agent a work item holds as text."""

from dataclasses import replace
from typing import assert_never

from flowgraph.task import NotStartedError, completed_already, unblock_first
from flowgraph.work_item.agent import Agent, Handed
from flowgraph.work_item.id import WorkItemId, work_item_id_text
from flowgraph.work_item.model import (
    BlockedWorkItem,
    CompletedWorkItem,
    RemovedAlreadyError,
    RemovedWorkItem,
    StartedWorkItem,
    WorkItem,
    WorkItemState,
)
from flowgraph.work_item.ports import LoadWorkItem, SaveWorkItem


def handed_started_work_item(started: StartedWorkItem, agent: Handed) -> StartedWorkItem:
    """The started work item handed to the agent, or to none."""
    return replace(started, agent=agent)


def handed_work_item(item: WorkItemState, agent: Agent) -> StartedWorkItem:
    """The started work item handed to the agent in place of the one it held.

    Raises NotStartedError when it is in Backlog, BlockedError when it is blocked,
    CompletedAlreadyError when it is completed and RemovedAlreadyError when it is removed.
    """
    match item:
        case StartedWorkItem():
            return handed_started_work_item(item, agent)
        case WorkItem():
            named = work_item_id_text(item.id)
            raise NotStartedError(f"{named} is in Backlog: its start names the agent with --agent")
        case BlockedWorkItem():
            raise unblock_first(work_item_id_text(item.id))
        case CompletedWorkItem():
            raise completed_already(work_item_id_text(item.id))
        case RemovedWorkItem():
            raise RemovedAlreadyError(item.id)
        case _ as unreachable:
            assert_never(unreachable)


def hand_work_item(
    *, item_id: WorkItemId, agent: Agent, load_work_item: LoadWorkItem, save_work_item: SaveWorkItem
) -> None:
    """Hand the started work item of that id to the agent and save it whole.

    Raises WorkItemNotFoundError when the record holds no such item, or the refusal of
    handed_work_item; nothing is saved.
    """
    save_work_item(handed_work_item(load_work_item(item_id), agent))


def agent_text(item: WorkItemState) -> str:
    """The name of the agent a started, blocked or completed work item holds; empty for none."""
    match item:
        case (
            StartedWorkItem(agent=Agent() as agent)
            | BlockedWorkItem(agent=Agent() as agent)
            | CompletedWorkItem(agent=Agent() as agent)
        ):
            return agent.name
        case (
            StartedWorkItem()
            | BlockedWorkItem()
            | CompletedWorkItem()
            | WorkItem()
            | RemovedWorkItem()
        ):
            return ""
        case _ as unreachable:
            assert_never(unreachable)
