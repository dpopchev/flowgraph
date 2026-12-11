"""The command the arguments of the command line name, run on the record: a write or a view.

A write is committed once it is made; a view says its text. Each raises the refusal of the
command, which the command line writes as a usage error.
"""

import argparse
from functools import partial
from pathlib import Path

from flowgraph.across.feature_item import (
    add_feature_item,
    complete_feature_item,
    is_feature_id,
    parent_named,
)
from flowgraph.across.knowledge_governed import governs_asked
from flowgraph.across.knowledge_supersede import supersedes_asked
from flowgraph.across.record_setting import set_setting, show_config, unset_setting
from flowgraph.across.relation_depends import amends_asked, depends_asked, filed_during_asked
from flowgraph.across.term_about import about_asked
from flowgraph.across.term_amend import amend_term_item, is_term_id
from flowgraph.across.term_item import add_term_item, relate_term_item
from flowgraph.command.amend import amend_named
from flowgraph.command.block import block_named, unblock_named
from flowgraph.command.note import note_named
from flowgraph.command.react import reacted
from flowgraph.command.remove import remove_named
from flowgraph.command.start import start_feature_item
from flowgraph.command.verify import verify_item, verify_item_no
from flowgraph.development import RunGate
from flowgraph.development.commit import OpenGit, Said, commit_written
from flowgraph.development.commit_task import commit_task
from flowgraph.development.release import release_trunk
from flowgraph.development.remove_started import branch_removed
from flowgraph.development.sync import sync_branch
from flowgraph.item.commands import Written, add_item, kind_named, reorder_item, write_task
from flowgraph.item.hand import hand_item
from flowgraph.item.moves import complete_item, start_item
from flowgraph.item.progress import note_progress
from flowgraph.knowledge import DECISION, DEVIATION, FINDING, make_mark
from flowgraph.parent import NO_CRITERION, realizes_asked
from flowgraph.parser.amend import means_beside
from flowgraph.parser.checks import check_command
from flowgraph.parser.land import land_said
from flowgraph.parser.start import start_named
from flowgraph.parser.stated import (
    amendment_given,
    criterion_added,
    decision_given,
    deviation_given,
)
from flowgraph.parser.views import view_said
from flowgraph.record import Config, Now
from flowgraph.status import status_output, tops_asked, tops_of
from flowgraph.status.next import start_limit, start_limit_of
from flowgraph.status.terminal import Width
from flowgraph.status.top import top_to_start
from flowgraph.store.store import Store
from flowgraph.tracker.port import OpenTracker
from flowgraph.tracker.said import before_move, drift_said, followed, push_said
from flowgraph.work_item import Complexity, make_complexity


def _complexity_asked(word: str | None) -> Complexity | None:
    """The complexity the option names; None when it is not given.

    Raises ComplexityError naming the three words when it is none of them.
    """
    return None if word is None else make_complexity(word)


def _written(
    args: argparse.Namespace, store: Store, now: Now, config: Config, cwd: Path, open_git: OpenGit
) -> Written | None:
    """Make the write the arguments name on the store; None when they name a view or no command.

    The configuration says whether a complete needs its commit; cwd, where fgraph runs, is where
    the paths a note governs are taken from. Raises the refusal of the write; nothing is saved.
    """
    match args.command:
        case "add" if args.kind == "task":
            return write_task(
                args.parent,
                args.title,
                args.output,
                args.description,
                store,
                now,
                args.check,
                args.guard,
            )
        case "add" if args.kind == "term":
            return add_term_item(args.name, args.means, store, now)
        case "relate":
            return relate_term_item(args.first, args.kind, args.second, store, args.remove)
        case "add" if args.kind == "feature":
            about = about_asked(args.about, store) or ()
            return add_feature_item(args.title, args.criterion, args.description, store, now, about)
        case "add":
            kind = kind_named(args.kind)
            under = parent_named(args.parent, store)
            criterion = criterion_added(args)
            depends_on = depends_asked(args.depends_on, None, store) or ()
            filed_during = filed_during_asked(args.filed_during, store)
            amends = amends_asked(args.amends, store)
            about = about_asked(args.about, store) or ()
            return add_item(
                kind,
                args.title,
                criterion,
                args.description,
                store,
                now,
                under,
                depends_on,
                filed_during,
                amends,
                about,
                _complexity_asked(args.complexity),
                realizes_asked(args.realizes) or NO_CRITERION,
            )
        case "amend" if is_term_id(args.id):
            return amend_term_item(args.id, args.means, means_beside(args), store, args.name)
        case "amend":
            amended = None if is_feature_id(args.id) else args.id
            parts = amendment_given(args, amended, store)
            return amend_named(args.id, parts, args.criterion, store, deviation_given(args, now))
        case "complete" if is_feature_id(args.id):
            return complete_feature_item(args.id, args.commit, store, now)
        case "complete":
            decision = decision_given(args, store, cwd, open_git)
            return complete_item(args.id, args.commit, store, now, config, decision)
        case "start" if is_feature_id(args.id):
            return start_feature_item(args.id, args.slug, store, now, config, args.agent)
        case "start":
            return start_item(args.id, args.slug, store, now, args.agent)
        case "block":
            return block_named(args.id, args.reason, args.waiting_on, store, now)
        case "unblock":
            return unblock_named(args.id, store)
        case "hand":
            return hand_item(args.id, args.agent, store)
        case "remove":
            ask = (about_asked(args.about, store) or (), governs_asked(args.governs, cwd, open_git))
            return remove_named(args.id, args.reason, store, now, args.superseded_by, *ask)
        case "note" if args.progress is not None:
            asked = (args.about, args.governs, args.mark, args.supersedes)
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
            return note_named(args.id, kind, text, store, now, about, governs, mark, supersedes)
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
    check_command(args, store, record, open_git, config, cwd, run_check, run_red)
    before = before_move(args.command, store, config.tracker)
    written = _written(args, store, now, config, cwd, open_git)
    if written is not None:
        written = reacted(written, store, now, config)
        said = branch_removed(
            written,
            commit_written(written, store, record, open_git, config),
            record,
            open_git,
            config,
        )
        return followed(before, store, config.tracker, open_tracker, said)
    match args.command:
        case "config" if args.action == "set":
            done = set_setting(args.key, args.value, store.load_settings, store.save_settings)
            return commit_written(done.written, store, record, open_git, done.config)
        case "config" if args.action == "unset":
            done = unset_setting(args.key, store.load_settings, store.save_settings)
            return commit_written(done.written, store, record, open_git, done.config)
        case "config":
            return Said(show_config(config))
        case "commit":
            return commit_task(args.id, args.message, store, record, open_git)
        case "land":
            landing = (store, now, record, open_git, config, run_gate, cwd, open_tracker)
            return followed(before, store, config.tracker, open_tracker, land_said(args, *landing))
        case "release":
            kept = (store, record, open_git, config)
            flags = {"bump_asked": args.bump, "yes": args.yes, "run_step": run_gate}
            return release_trunk(args.version, *kept, **flags)
        case "sync":
            return sync_branch(record, open_git, config)
        case "tracker" if args.action == "push":
            return push_said(store, config, open_tracker, record, open_git)
        case "tracker" if args.action == "drift":
            return drift_said(store, config, open_tracker, record, open_git)
        case "status":
            limit = start_limit_of(config)
            tops = tops_asked(tops_of(config.status), every=args.all, backlog=args.backlog)
            return Said(status_output(store, tops, args.format, width(), limit, args.short))
        case _:
            return view_said(args, store, cwd, open_git, record, config)
