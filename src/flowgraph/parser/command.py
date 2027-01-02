"""The command the arguments of the command line name, run on the record: a write or a view.

A write is committed once it is made; a view says its text. Each raises the refusal of the
command, which the command line writes as a usage error.
"""

import argparse
from functools import partial
from pathlib import Path

from flowgraph.about.regions import refuse_about
from flowgraph.across.external_asked import external_name_asked
from flowgraph.across.feature_item import (
    add_feature_item,
    complete_feature,
    is_feature_id,
)
from flowgraph.across.knowledge_governed import governs_asked
from flowgraph.across.knowledge_supersede import supersedes_asked
from flowgraph.across.record_setting import set_setting, show_config, unset_setting
from flowgraph.across.term_about import about_asked
from flowgraph.across.term_amend import amend_term_item, is_term_id
from flowgraph.across.term_item import add_term_item, relate_term_item
from flowgraph.command.amend import amend_any_item
from flowgraph.command.block import block_any_item, unblock_any_item
from flowgraph.command.note import note_any_item
from flowgraph.command.place import place_line
from flowgraph.command.react import react
from flowgraph.command.record_push import record_push_said
from flowgraph.command.release_record import tags_by
from flowgraph.command.remove import remove_any_item
from flowgraph.command.start import start_feature
from flowgraph.command.status_said import status_said
from flowgraph.command.tracker_pull import tracker_said
from flowgraph.command.verify import verify_item, verify_item_no
from flowgraph.development import RunGate
from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.commit_task import commit_task
from flowgraph.development.release import release_trunk
from flowgraph.development.remove_started import branch_removed
from flowgraph.development.risk_branch import branch_dropped
from flowgraph.development.spike_task import spike_task_asked, task_check_given
from flowgraph.development.sync import sync_branch
from flowgraph.item.commands import Written, reorder_item, write_task
from flowgraph.item.hand import hand_item
from flowgraph.item.moves import complete_item, start_item
from flowgraph.item.progress import note_progress
from flowgraph.item.risk_close import close_risk, risk_closing
from flowgraph.knowledge import DECISION, DEVIATION, FINDING, make_mark
from flowgraph.parser.added import item_added
from flowgraph.parser.amend import means_beside
from flowgraph.parser.checks import check_command
from flowgraph.parser.land import land_said
from flowgraph.parser.start import start_named
from flowgraph.parser.stated import (
    amend_description_checked,
    amendment_given,
    decision_given,
    deviation_given,
)
from flowgraph.parser.views import view_said
from flowgraph.record import Config, Now
from flowgraph.status.next import start_limit
from flowgraph.status.terminal import Width
from flowgraph.status.top import top_to_start
from flowgraph.status.watch import Wait
from flowgraph.store.store import Store
from flowgraph.term.process import TermOf
from flowgraph.tracker.port import OpenTracker
from flowgraph.tracker.said import before_move, followed
from flowgraph.work_item.amend import NameTakenBack
from flowgraph.work_kind import WorkKind


def _written(
    args: argparse.Namespace, store: Store, now: Now, config: Config, cwd: Path, open_git: OpenGit
) -> Written | None:
    """Make the write the arguments name on the store; None when they name a view or no command.

    The configuration says whether a complete needs its commit; cwd, where fgraph runs, is where
    the paths a note governs are taken from. Raises the refusal of the write; nothing is saved.
    """
    match args.command:
        case "add" if args.kind == "task":
            enabled = config.development.enabled
            return write_task(
                args.parent,
                args.title,
                args.output,
                args.description,
                store,
                now,
                task_check_given(args.parent, args.check, enabled),
                args.guard or spike_task_asked(args.parent, args.check, enabled),
            )
        case "add" if args.kind == "term":
            return add_term_item(args.name, args.means, store, now)
        case "relate":
            return relate_term_item(args.first, args.kind, args.second, store, args.remove)
        case "add" if args.kind == WorkKind.FEATURE:
            about = about_asked(args.about, store) or ()
            named = external_name_asked(args.external_name, store, config.tracker.name)
            made = (args.title, args.criterion, args.description, store, now, about, named)
            return add_feature_item(*made)
        case "add":
            return item_added(args, store, now, config.tracker.name)
        case "amend" if is_term_id(args.id):
            side = None if args.side is None else TermOf(args.side)
            beside = means_beside(args)
            return amend_term_item(
                args.id, args.means, beside, store, args.name, side, args.category
            )
        case "amend":
            amend_description_checked(args)
            amended = None if is_feature_id(args.id) else args.id
            parts = amendment_given(args, amended, store)
            if parts.external_name not in (None, NameTakenBack.NONE):
                external_name_asked(args.external_name, store, config.tracker.name, args.id)
            return amend_any_item(args.id, parts, args.criterion, store, deviation_given(args, now))
        case "complete" if is_feature_id(args.id):
            return complete_feature(args.id, args.commit, store, now)
        case "complete" if risk_closing(args.id, args.answer, store):
            decision = decision_given(args, store, cwd, open_git)
            return close_risk(args.id, args.commit, store, now, decision)
        case "complete":
            decision = decision_given(args, store, cwd, open_git)
            return complete_item(args.id, args.commit, store, now, config, decision)
        case "start" if is_feature_id(args.id):
            return start_feature(args.id, args.slug, store, now, config, args.agent)
        case "start":
            return start_item(args.id, args.slug, store, now, args.agent)
        case "block":
            return block_any_item(args.id, args.reason, args.waiting_on, store, now)
        case "unblock":
            return unblock_any_item(args.id, store)
        case "hand":
            return hand_item(args.id, args.agent, store)
        case "remove":
            ask = (about_asked(args.about, store) or (), governs_asked(args.governs, cwd, open_git))
            return remove_any_item(args.id, args.reason, store, now, args.superseded_by, *ask)
        case "note" if args.progress is not None:
            asked = (args.about, args.governs, args.mark, args.supersedes, args.side)
            return note_progress(args.id, args.progress, store, now, *asked)
        case "note":
            kind, text = next(
                (kind, text)
                for kind, text in (
                    (FINDING, args.finding),
                    (DECISION, args.decision),
                    (DEVIATION, args.deviation),
                )
                if text is not None
            )
            about = about_asked(args.about, store) or ()
            governs = governs_asked(args.governs, cwd, open_git)
            mark = make_mark(args.mark)
            supersedes = supersedes_asked(args.supersedes, store)
            side = args.side or ""
            return note_any_item(
                args.id, kind, text, store, now, about, governs, mark, supersedes, side
            )
        case "place":
            return place_line(args.ref, args.side, store)
        case "verify" if args.no is not None:
            return verify_item_no(args.id, args.no, store, now)
        case "verify":
            return verify_item(args.id, args.yes, store, now)
        case "reorder":
            return reorder_item(args.id, args.before, store)
        case _:
            return None


def command_said(
    args: argparse.Namespace,
    store: Store,
    now: Now,
    record: Path,
    open_git: OpenGit,
    width: Width,
    config: Config,
    run_gate: RunGate,
    cwd: Path,
    run_check: RunGate,
    run_red: RunGate,
    open_tracker: OpenTracker,
    wait: Wait,
) -> Said | None:
    """Run the command the arguments name on the record; None when they name none.

    The directory fgraph runs in, cwd, is where the path of fgraph about a file is taken from.

    The checks of the command run first, in check_command, before its write is made. A start
    given no id takes the first line of the Backlog that can start, read before those checks.

    A write is committed once it is made. The lines of status are cut to the width, when there
    is one. The configuration says whether a start branches, how many work items are started at
    once, whether a landing is taken and the gate it runs through run_gate; the complete of a
    Task runs its check through run_check, its red run silently through run_red. A set of the
    configuration is committed by the configuration it leaves, so one that turns the commits off
    is left uncommitted. A release tags main, after the bump the configuration names, run through
    run_gate, and pushes the tag when the configuration says so. A tracker push creates the
    counterparts in the tracker open_tracker opens and commits the names they were given; when
    the tracker fails midway, the names got before are committed, then its failure is raised,
    so the restore of a refusal does not take them back. Raises the refusal.
    """
    args = start_named(args, partial(top_to_start, store, start_limit(config.development)))
    check_command(args, store, record, open_git, config, cwd, run_check, run_red, run_gate)
    before = before_move(args.command, store, config.tracker, record)
    closing = args.command == "complete" and risk_closing(args.id, args.answer, store)
    written = _written(args, store, now, config, cwd, open_git)
    if written is not None:
        written = react(written, store, now, config)
        said = branch_removed(
            written,
            commit_written(written, store, record, open_git, config),
            record,
            open_git,
            config,
        )
        if closing and config.development.enabled:
            said = branch_dropped(args.id, said, record, open_git)
        return followed(before, store, config.tracker, open_tracker, said)
    match args.command:
        case "config" if args.action == "set":
            noted = refuse_about(args.key, args.value, open_git(record))
            done = set_setting(args.key, args.value, store.load_settings, store.save_settings)
            return noted(commit_written(done.written, store, record, open_git, done.config))
        case "config" if args.action == "unset":
            done = unset_setting(args.key, store.load_settings, store.save_settings)
            return commit_written(done.written, store, record, open_git, done.config)
        case "config":
            return Said(show_config(config))
        case "commit":
            return commit_task(args.id, args.message, store, record, open_git)
        case "land":
            landing = (store, now, record, open_git, config, run_gate, cwd, open_tracker, wait)
            return followed(before, store, config.tracker, open_tracker, land_said(args, *landing))
        case "release":
            kept = (store, record, open_git, config)
            flags = {"bump_asked": args.bump, "yes": args.yes, "run_step": run_gate}
            made = tags_by(config, open_tracker, now, wait)
            return release_trunk(args.version, *kept, **flags, tag_release=made)
        case "sync":
            return sync_branch(record, open_git, config)
        case "tracker":
            return tracker_said(args, store, config, open_tracker, record, open_git, now)
        case "record":
            return record_push_said(record, open_git, config, open_tracker, now, wait)
        case "status":
            return status_said(args, store, config, record, now, width)
        case _:
            return view_said(args, store, cwd, open_git, record, config)
