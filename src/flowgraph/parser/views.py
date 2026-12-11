"""The views a command line asks for: knowledge, terms, graph, about, show, context, each text."""

import argparse
from pathlib import Path

from flowgraph.about import about_item
from flowgraph.about.line import line_shown
from flowgraph.about.several import SEVERAL_THROUGH, several_about
from flowgraph.about.through import AboutThroughError, through_item
from flowgraph.across.done_item import done_of
from flowgraph.across.feature_item import show_any_item
from flowgraph.across.knowledge_document import knowledge_output
from flowgraph.across.term_document import terms_output
from flowgraph.brief.path_scope import path_scope
from flowgraph.brief.read import brief_output
from flowgraph.context import context_output
from flowgraph.development.commit import OpenGit, Said
from flowgraph.goal.read import goal_output
from flowgraph.graph import graph_text
from flowgraph.item.id import id_spelled, is_task_id
from flowgraph.item.moves import load_holder
from flowgraph.record import Config, branched
from flowgraph.record.archive import check_archived
from flowgraph.shortfall import shortfall_output
from flowgraph.shortfall.disk import docs_on, modules_on, on_disk, tree_root
from flowgraph.status import tops_of
from flowgraph.status.next import start_limit_of
from flowgraph.store.store import Store
from flowgraph.task import TaskNotFoundError, parse_task_id
from flowgraph.tracker import plan_output


def holds_task(text: str, store: Store) -> bool:
    """True when the text is written as the id of a Task the record holds; False for any other."""
    spelled = id_spelled(text)
    if not is_task_id(spelled):
        return False
    try:
        load_holder(store)(parse_task_id(spelled))
    except TaskNotFoundError:
        return False
    return True


def view_said(
    args: argparse.Namespace,
    store: Store,
    cwd: Path,
    open_git: OpenGit,
    record: Path,
    config: Config,
) -> Said | None:
    """Say the text of the view the arguments name; None when they name none.

    The directory fgraph runs in, cwd, is where the path of fgraph about a file is taken from;
    the record is where git is asked for the branch and the worktree of a brief, and the
    configuration says who drives the goal and how many work items it runs at once, and where the
    archive of board 1 is, which show names for an id of board 1. scope answers by the status
    of its Said whether the brief names a path. Raises the refusal of the view; nothing is written.
    """
    match args.command:
        case "knowledge":
            return Said(
                knowledge_output(
                    args.format,
                    args.kind,
                    args.about,
                    store,
                    args.search,
                    args.live,
                    args.unreached,
                    args.mark,
                    config.time.zone,
                )
            )
        case "terms":
            return Said(terms_output(args.format, store, args.names))
        case "graph":
            return Said(graph_text(args.format, store))
        case "about":
            if len(args.id) > 1:
                if not args.through:
                    raise AboutThroughError(SEVERAL_THROUGH)
                return Said(
                    several_about(args.id, store, cwd, open_git, args.format, config.time.zone)
                )
            if args.through:
                return Said(
                    through_item(args.id[0], store, cwd, open_git, args.format, config.time.zone)
                )
            return Said(
                about_item(args.id[0], store, cwd, open_git, record, args.format, config.time.zone)
            )
        case "brief":
            return brief_output(
                args.id,
                args.format,
                store,
                record,
                open_git,
                not_named=args.not_named,
                zone=config.time.zone,
            )
        case "goal":
            return Said(goal_output(args.id, args.hours, store, config.development))
        case "scope":
            branches = branched(config.development)
            return path_scope(args.path, cwd, store, record, open_git, branches)
        case "context":
            return Said(
                context_output(
                    args.budget,
                    store,
                    tops_of(config.status),
                    start_limit_of(config),
                    config.time.zone,
                )
            )
        case "shortfall":
            root = tree_root(record, open_git)
            work_tree = open_git(record)
            renamed = None if work_tree is None else work_tree.renamed
            return Said(
                shortfall_output(
                    args.format,
                    store,
                    on_disk(root),
                    docs_on(root),
                    renamed,
                    modules=modules_on(root),
                )
            )
        case "tracker":
            return Said(plan_output(store, config.tracker))
        case "show":
            if "#" in args.id:
                return Said(line_shown(args.id, store, args.format, config.time.zone))
            if not holds_task(args.id, store):
                check_archived(args.id, config.archive, record)
            done = done_of(config, open_git, record, store.releases.find_install)
            return Said(show_any_item(args.id, store, args.format, done, config.time.zone))
        case _:
            return None
