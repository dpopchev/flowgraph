"""The checks a command passes before it writes: each raises the refusal of the command.

A check reads the record and the repository and changes nothing; the write that follows it
is made by the command only when every check of the command passed.
"""

import argparse
from pathlib import Path

from flowgraph.across.relation_depends import check_start_waits
from flowgraph.across.term_amend import is_term_id
from flowgraph.command.start import check_start_under_feature
from flowgraph.command.start_branch import check_branch_free
from flowgraph.development import RunGate, check_slug_branched
from flowgraph.development.approval import check_approved, check_release_approved
from flowgraph.development.commit import OpenGit
from flowgraph.development.commit_gate import check_commit_gate
from flowgraph.development.commit_held import check_commit_held
from flowgraph.development.complete_worktree import check_complete_in_worktree
from flowgraph.development.driver import check_complexity
from flowgraph.development.limits import check_agent_limit, check_started_limit
from flowgraph.development.named_files import check_files_named
from flowgraph.development.named_sha import check_sha_names_task
from flowgraph.development.on_main import check_complete_on_main, check_start_on_main
from flowgraph.development.overlap import check_files_free
from flowgraph.development.parallel import check_parallel
from flowgraph.development.remove_started import check_remove_on_main
from flowgraph.development.risk_branch import check_branch_clean
from flowgraph.development.spike_task import (
    check_one_task,
    check_spike_task_amended,
    check_spike_task_unchecked,
    task_check_given,
)
from flowgraph.development.task_check import check_task_amended, check_task_checked
from flowgraph.development.task_lint import check_task_lint
from flowgraph.development.task_red import check_task_red
from flowgraph.development.task_run import check_task_run
from flowgraph.development.task_scope import check_task_in_worktree
from flowgraph.item.id import is_task_id
from flowgraph.item.risk_close import risk_closing
from flowgraph.parser.amend import means_beside
from flowgraph.record import CONFIG, Config
from flowgraph.store.store import Store
from flowgraph.work_item import NoSuchPartError
from flowgraph.work_item.agent import check_agent_taken
from flowgraph.work_item.amend_criterion import listed


def check_side_alone(args: argparse.Namespace) -> None:
    """Raise NoSuchPartError for a --side on the id of an item or given beside another part."""
    if not is_term_id(args.id):
        raise NoSuchPartError(f"{args.id} has no side: only a term is put on a side by it")
    beside = (*(("--means",) if args.means is not None else ()), *means_beside(args))
    if beside:
        raise NoSuchPartError(f"{args.id} has no {listed(beside)}: --side is given alone")


def check_category_alone(args: argparse.Namespace) -> None:
    """Raise NoSuchPartError for a --category on the id of an item or given beside another part."""
    if not is_term_id(args.id):
        raise NoSuchPartError(f"{args.id} has no category: only a term is given one by it")
    beside = (
        *(("--means",) if args.means is not None else ()),
        *(("--side",) if args.side is not None else ()),
        *means_beside(args),
    )
    beside = tuple(each for each in beside if each != "--category")
    if beside:
        raise NoSuchPartError(f"{args.id} has no {listed(beside)}: --category is given alone")


def check_command(
    args: argparse.Namespace,
    store: Store,
    record: Path,
    open_git: OpenGit,
    config: Config,
    cwd: Path,
    run_check: RunGate,
    run_red: RunGate,
    run_gate: RunGate,
) -> None:
    """Raise the refusal of the command when one of the checks before its write fails.

    A complete refuses a commit the repository does not hold, then a commit of a Task that changed
    a file its brief does not name (S-0142), or that changes none of the files its brief names
    (B-0135), before the check of its Task runs; then the check
    is run once more at the parent of the first work commit of the Task, its test files taken from
    the commit given, silently through run_red,
    and a RedFirst check that exits 0 there is refused (B-0047); last, development.lint is run on
    the files the commit changed and a non-zero status refuses the complete (B-0127).
    A start checks, last, that the branch it would make is not there already.
    A block, an unblock or a commit of a Task is checked in the worktree of its work item before
    the copy of main is read (B-0032); a commit then runs the check of its Task, as the complete
    does, and is refused while it fails (B-0093). A remove of a started or a blocked work item is
    made on main alone.
    An amend of a Task that gives a check is refused with the development off (S-0144), and
    first when a Spike holds the Task, as the add of it is (B-0237).
    A commit of the last open Task of its work item then runs the gate and is refused while it
    fails (S-0303).
    A land is held for the developer under development.approver = developer before any git step
    (S-0099), ahead of the other refusals of a landing.
    A start checks that no started work item names a source or test file its Tasks name (S-0168).
    A start is refused past limits.started and limits.agent, a hand past limits.agent (S-0191).
    """
    if args.command == "complete":
        check_complete_on_main(args.id, record, open_git)
        if config.development.enabled:
            check_complete_in_worktree(args.id, store, record, open_git)
        if risk_closing(args.id, args.answer, store):
            if config.development.enabled:
                check_branch_clean(args.id, record, open_git)
            return
        check_commit_held(args.id, args.commit, record, open_git, config)
        check_files_named(args.id, args.commit, store, record, open_git, config)
        check_sha_names_task(args.id, args.commit, store, record, open_git, config)
        check_task_run(args.id, store, record, open_git, cwd, run_check)
        check_task_red(args.id, args.commit, store, record, open_git, config, cwd, run_red)
        check_task_lint(args.id, args.commit, store, record, open_git, config, cwd)
    if args.command == "start":
        check_slug_branched(args.id, args.slug, config.development.enabled, record / CONFIG)
        check_agent_taken(args.id, args.agent, config.development.enabled, record / CONFIG)
        check_start_on_main(args.id, record, open_git)
        check_start_under_feature(args.id, store)
        check_start_waits(args.id, store)
        check_parallel(args.id, store.find_work_item_rows, config)
        check_files_free(args.id, store, config.development.shared_paths)
        check_started_limit(args.id, store.find_work_item_rows, config)
        check_agent_limit(args.id, args.agent, store.find_work_item_rows, config)
        check_complexity(args.id, store.load_work_item, config)
        check_branch_free(args.id, args.slug, store, record, open_git, config)
    if args.command == "add" and args.kind == "task":
        enabled = config.development.enabled
        check_spike_task_unchecked(args.parent, args.check)
        check_one_task(args.parent, enabled, store)
        built = task_check_given(args.parent, args.check, enabled)
        check_task_checked(built, enabled, record / CONFIG)
    if args.command == "amend" and is_task_id(args.id):
        check_spike_task_amended(args.id, args.check, store)
        check_task_amended(args.check, config.development.enabled, record / CONFIG)
    if args.command == "amend" and args.means is not None and not is_term_id(args.id):
        raise NoSuchPartError(f"{args.id} has no means: only a term is amended by it")
    if args.command == "amend" and args.name is not None and not is_term_id(args.id):
        raise NoSuchPartError(f"{args.id} has no name: only a term is renamed by it")
    if args.command == "amend" and args.category is not None:
        check_category_alone(args)
    elif args.command == "amend" and args.side is not None:
        check_side_alone(args)
    if args.command == "hand":
        check_agent_taken(args.id, args.agent, config.development.enabled, record / CONFIG)
        check_agent_limit(args.id, args.agent, store.find_work_item_rows, config)
    if args.command in ("block", "unblock", "commit"):
        check_task_in_worktree(args.id, store, record, open_git)
    if args.command == "commit":
        check_task_run(args.id, store, record, open_git, cwd, run_check, "commit")
        check_commit_gate(args.id, store, record, open_git, config, cwd, run_gate)
    if args.command == "remove":
        check_remove_on_main(args.id, store, record, open_git)
    if args.command == "release":
        check_release_approved(args.approved, bool(args.yes or args.version or args.bump), config)
    if args.command == "land":
        check_approved(args.id, args.approved, config)
