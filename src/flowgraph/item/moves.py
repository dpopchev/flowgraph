"""The moves of an item named by its id: its start, its block and unblock, its complete.

Each reads the id, runs the move of the work item or of the Task on the store and returns what
the write says with the message of its commit; each raises the refusal of the move.
"""

from dataclasses import replace
from datetime import datetime
from typing import assert_never

from flowgraph import work_item
from flowgraph.criterion import (
    NO_COMMIT,
    Commit,
    CommitNeededError,
    Decision,
    DecisionError,
    Evidence,
    NoCommit,
    NoReply,
    make_commit,
    said,
)
from flowgraph.item.commands import MESSAGE, ToBranch, Written
from flowgraph.item.happened import WorkItemCompleted
from flowgraph.item.id import parse_item_id
from flowgraph.item.risk_complete import check_mitigated, decision_mark, risk_evidence
from flowgraph.knowledge import DECISION, KnowledgeLine, Mark, make_knowledge_line
from flowgraph.record import DEVELOPMENT_ENABLED, Config, Now
from flowgraph.risk import RISK
from flowgraph.store.store import HELD_KINDS, Store
from flowgraph.task import TaskId, task_id_text
from flowgraph.work_item import WorkItemId, parse_work_item_id, work_item_id_text
from flowgraph.work_item.agent import NO_AGENT, AgentError, make_agent
from flowgraph.work_item.slug import SlugError, make_slug, slug_of_title


def load_holder(store: Store) -> work_item.LoadHolder:
    """The load of the work item that holds a Task, among the items of every kind."""

    def holder(task_id: TaskId) -> work_item.WorkItemState:
        ids = [
            parse_work_item_id(kind, row.id)
            for kind in HELD_KINDS
            for row in store.find_work_item_rows(kind)
        ]
        return work_item.holder_of(task_id, ids, store.load_work_item)

    return holder


def start_item(
    item: str, slug: str | None, store: Store, now: Now, agent: str | None = None
) -> Written:
    """Start the work item or the Task of that id; what the write says.

    A work item names the branch to check out at the commit of its start: its slug is the one
    given, else the slug of its title; it is handed to the agent given, none by default. Raises
    ItemIdError when the text is no id, SlugError when the slug is none or is given for a Task,
    AgentError when the agent is none or is given for a Task, or the refusal of the start;
    nothing is saved.
    """
    match parse_item_id(item, HELD_KINDS):
        case WorkItemId() as item_id:
            title = store.load_work_item(item_id).title
            named = make_slug(slug) if slug is not None else slug_of_title(title)
            handed = NO_AGENT if agent is None else make_agent(agent)
            work_item.start_work_item(
                item_id=item_id,
                load_work_item=store.load_work_item,
                save_work_item=store.save_work_item,
                now=now,
                agent=handed,
            )
            text = work_item_id_text(item_id)
            message = MESSAGE.format(f"start {text}")
            return Written(f"started {text}\n", message, ToBranch(item_id, named))
        case TaskId() as task_id:
            if slug is not None:
                raise SlugError(f"--slug names the branch of a work item: {item} is a Task")
            if agent is not None:
                raise AgentError(f"--agent names the agent of a work item: {item} is a Task")
            holder = work_item.start_task(
                task_id=task_id,
                load_holder=load_holder(store),
                save_work_item=store.save_work_item,
                now=now,
            )
            task = f"{task_id_text(task_id)} of {work_item_id_text(holder)}"
            return Written(f"started {task}\n", MESSAGE.format(f"start {task}"))
        case _ as unreachable:
            assert_never(unreachable)


def block_item(item: str, reason: str, waiting_on: str, store: Store, now: Now) -> Written:
    """Block the started work item or Task of that id for the reason given; what the write says.

    A work item is named alone, a Task with its work item. Raises ItemIdError when the text is
    no id, or the refusal of the block; nothing is saved.
    """
    match parse_item_id(item, HELD_KINDS):
        case WorkItemId() as item_id:
            work_item.block_work_item(
                item_id=item_id,
                reason=reason,
                waiting_on=waiting_on,
                load_work_item=store.load_work_item,
                save_work_item=store.save_work_item,
                now=now,
            )
            blocked = work_item_id_text(item_id)
        case TaskId() as task_id:
            holder = work_item.block_task(
                task_id=task_id,
                reason=reason,
                waiting_on=waiting_on,
                load_holder=load_holder(store),
                save_work_item=store.save_work_item,
                now=now,
            )
            blocked = f"{task_id_text(task_id)} of {work_item_id_text(holder)}"
        case _ as unreachable:
            assert_never(unreachable)
    return Written(f"blocked {blocked}\n", MESSAGE.format(f"block {blocked}"))


def unblock_item(item: str, store: Store) -> Written:
    """Unblock the blocked work item or Task of that id; what the write says.

    A work item is named alone, a Task with its work item. Raises ItemIdError when the text is
    no id, or the refusal of the unblock; nothing is saved.
    """
    match parse_item_id(item, HELD_KINDS):
        case WorkItemId() as item_id:
            work_item.unblock_work_item(
                item_id=item_id,
                load_work_item=store.load_work_item,
                save_work_item=store.save_work_item,
            )
            unblocked = work_item_id_text(item_id)
        case TaskId() as task_id:
            holder = work_item.unblock_task(
                task_id=task_id, load_holder=load_holder(store), save_work_item=store.save_work_item
            )
            unblocked = f"{task_id_text(task_id)} of {work_item_id_text(holder)}"
        case _ as unreachable:
            assert_never(unreachable)
    return Written(f"unblocked {unblocked}\n", MESSAGE.format(f"unblock {unblocked}"))


def _evidence_given(named: str, sha: str | None, config: Config) -> Evidence:
    """The evidence a complete of the item of that name gives: the commit of the sha, or none.

    The commit is the evidence of the development, so a complete needs one with it on alone.
    Raises CommitNeededError naming the option and the key when none is given then, and
    CommitError when the sha is no commit.
    """
    if sha is not None:
        return make_commit(sha)
    if config.development.enabled:
        needed = f"the development is on, {DEVELOPMENT_ENABLED} = true"
        raise CommitNeededError(f"{named} is completed with --commit: {needed}")
    return NO_COMMIT


def at_evidence(evidence: Evidence) -> str:
    """The words a completion says its evidence with: ' at' and the sha of its commit, or none."""
    match evidence:
        case Commit():
            return f" at {evidence.sha}"
        case NoCommit():
            return ""
        case _ as unreachable:
            assert_never(unreachable)


def _completed(named: str, evidence: Evidence) -> Written:
    """What the complete of the item of that name says: the commit it is completed at, if any."""
    at = at_evidence(evidence)
    return Written(f"completed {named}{at}\n", MESSAGE.format(f"complete {named}"))


def _decision_line(decision: Decision, when: datetime, mark: Mark) -> KnowledgeLine:
    """The decision line of a Spike or a Risk with that mark, its answer in its text, at when.

    Raises EmptyPartError naming the decision when it is blank.
    """
    spoken = said("decision", decision.text)
    text = (
        spoken if isinstance(decision.answer, NoReply) else f"{spoken} (answer {decision.answer})"
    )
    return make_knowledge_line(DECISION, text, when, decision.about, decision.governs, mark)


def complete_item(
    item: str,
    sha: str | None,
    store: Store,
    now: Now,
    config: Config,
    decision: Decision | None = None,
) -> Written:
    """Complete the work item or the Task of that id, in the commit given; what the write says.

    With the development on a commit is needed; with it off none is, and one given is kept. A
    Risk with no Task is completed with no commit, and refuses one. A Spike is completed with the
    decision that answers its hypothesis, a Risk with the decision and its answer. A work item is
    saved alone and the write says in `happened` that it is completed: the last work item of a
    started Feature says so in happened, and reacted completes the Feature in the same write.
    Raises ItemIdError when the text is no id, CommitError when the sha is no commit,
    CommitNeededError when the development needs one, DecisionError when a Spike or a Risk has
    no decision or no answer, a Risk is mitigated with no item it depends on completed, or
    another item is given a decision, or the refusal of the complete; nothing is saved.
    """
    match parse_item_id(item, HELD_KINDS):
        case WorkItemId() as item_id:
            text = work_item_id_text(item_id)
            held = store.load_work_item(item_id)
            if item_id.kind == RISK and not held.tasks:
                evidence = risk_evidence(text, sha)
            else:
                evidence = _evidence_given(text, sha, config)
            check_mitigated(held, decision, store)
            when = now()
            line = None
            if decision is not None:
                line = _decision_line(decision, when, decision_mark(held, decision))
            done = work_item.completed_work_item(held, when, evidence, decision, line=line)
            store.save_work_item(done)
            written = _completed(text, evidence)
            return replace(written, happened=(WorkItemCompleted(done),))
        case TaskId() as task_id:
            named = task_id_text(task_id)
            if decision is not None:
                raise DecisionError(
                    f"{named} takes no decision: only a Spike or a Risk is completed with one"
                )
            evidence = _evidence_given(named, sha, config)
            holder = work_item.complete_task(
                task_id=task_id,
                commit=evidence,
                load_holder=load_holder(store),
                save_work_item=store.save_work_item,
                now=now,
            )
            return _completed(f"{named} of {work_item_id_text(holder)}", evidence)
        case _ as unreachable:
            assert_never(unreachable)
