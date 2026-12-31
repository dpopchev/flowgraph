"""The views a command line asks for: knowledge, terms, graph, about, show, context, each text."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from flowgraph.about import about_said
from flowgraph.about.domains_shared_said import NO_ID, shared_said
from flowgraph.about.line import line_shown
from flowgraph.about.several import SEVERAL_THROUGH, several_about
from flowgraph.about.through import AboutThroughError, through_item
from flowgraph.across.delivery_moves import delivery_said
from flowgraph.across.done_item import done_of
from flowgraph.across.feature_item import show_any_item
from flowgraph.across.knowledge_document import knowledge_output
from flowgraph.across.term_document import terms_output
from flowgraph.brief.path_scope import path_scope
from flowgraph.brief.read import brief_output
from flowgraph.context import context_output
from flowgraph.development.commit import OpenGit, Said, WorkTree
from flowgraph.goal.read import goal_output
from flowgraph.graph import graph_text
from flowgraph.item.id import id_spelled, is_task_id
from flowgraph.item.moves import load_holder
from flowgraph.record import Config, branched
from flowgraph.record.archive import check_archived
from flowgraph.shortfall import shortfall_output
from flowgraph.shortfall.disk import docs_on, modules_on, on_disk, tree_root
from flowgraph.shortfall.modules import listed_modules
from flowgraph.shortfall.since import NoWorkTreeError, since_output, state_now, state_of
from flowgraph.status import tops_of
from flowgraph.status.next import start_limit_of
from flowgraph.store.store import Store
from flowgraph.task import TaskNotFoundError, parse_task_id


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


def since_said(
    ref: str,
    format_: str,
    store: Store,
    record: Path,
    work_tree: WorkTree | None,
    exclude: Sequence[str] = (),
) -> Said:
    """Say the gaps of the state now that the state of the ref has not, the status 1 with one.

    Both states are read by one rule (S-0331#3): the state now is the record in the store and the
    files under src/ git tracks or could add, uncommitted work included, read from the disk; the
    state of the ref is read from git in one read of its tree; a file under an excluded path is
    read in neither (S-0402). Raises NoWorkTreeError for a record
    in no git work tree and UnknownRefError for a ref git does not know.
    """
    if work_tree is None:
        raise NoWorkTreeError
    folder = record.resolve().relative_to(work_tree.path.resolve()).as_posix()
    files = work_tree.source_files(["src"])
    now = state_now(store, listed_modules(work_tree.path, files, exclude))
    then = state_of(work_tree.tree_at(ref, folder), folder, ref, exclude)
    out, status = since_output(format_, ref, now, then)
    return Said(out, status=status)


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
                    args.side,
                    config.time.zone,
                    args.unplaced,
                )
            )
        case "delivery":
            return Said(delivery_said(config))
        case "terms":
            return Said(terms_output(args.format, store, args.names, args.category))
        case "graph":
            return Said(graph_text(args.format, store, args.side))
        case "about":
            if not args.id:
                if not args.domains:
                    args.usage_error(NO_ID)
                return shared_said(
                    store, open_git, record, args.format, config.about.regions, config.about.exclude
                )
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
            return about_said(
                args.id[0],
                store,
                cwd,
                open_git,
                record,
                args.format,
                config.time.zone,
                args.domains,
                config.about.regions,
                config.about.exclude,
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
            return Said(
                goal_output(args.id, args.hours, store, config.development, config.limits.started)
            )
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
            if args.since is not None:
                return since_said(
                    args.since, args.format, store, record, work_tree, config.about.exclude
                )
            renamed = None if work_tree is None else work_tree.renamed
            return Said(
                shortfall_output(
                    args.format,
                    store,
                    on_disk(root),
                    docs_on(root),
                    renamed,
                    modules=modules_on(root, config.about.exclude),
                )
            )
        case "show":
            if "#" in args.id:
                return Said(line_shown(args.id, store, args.format, config.time.zone))
            if not holds_task(args.id, store):
                check_archived(args.id, config.archive, record)
            done = done_of(config, open_git, record, store.releases.find_install)
            return Said(show_any_item(args.id, store, args.format, done, config.time.zone))
        case _:
            return None
