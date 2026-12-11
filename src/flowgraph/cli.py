"""The `fgraph` command line: it locates the record and runs the command on it.

Without a command it shows the help menu and names the record. The command the arguments name
is run on the record by flowgraph.parser.command.
"""

import importlib
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import assert_never

from flowgraph.development import RunGate, run_gate, run_quiet
from flowgraph.development.branch_age import aged
from flowgraph.development.commit import OpenGit, open_git
from flowgraph.development.config_git import record_named
from flowgraph.development.scope import scope_in, within, worktree_of_item
from flowgraph.development.task_started import passing_warning
from flowgraph.development.worktrees import (
    across_worktrees,
    held_elsewhere,
    lock_across,
    read_record,
)
from flowgraph.graph.read import check_relations
from flowgraph.mcp.stdio import Serve
from flowgraph.parser import REFUSED, build_command_line, help_asked
from flowgraph.parser.add_warnings import add_warnings
from flowgraph.parser.command import command_said
from flowgraph.parser.ids import ids_read
from flowgraph.parser.init import init_record
from flowgraph.parser.locked import takes_lock
from flowgraph.parser.not_given import (
    no_check,
    no_config,
    no_dir,
    no_gate,
    no_lock,
    no_red,
    no_removal,
    no_seed,
    no_serve,
    no_tracker,
    no_version,
    no_wait,
)
from flowgraph.parser.seed import Seed, seed_said
from flowgraph.record import (
    FindNamed,
    Found,
    Given,
    GivenMissing,
    IsDir,
    LoadConfig,
    NamedMissing,
    NotFound,
    Now,
    locate,
    no_name,
    read_config,
    why_missing,
    why_no_record,
)
from flowgraph.record.init import MakeDir, RemoveDir
from flowgraph.record.lock import LockRecord
from flowgraph.record.parse_memo import make_memo
from flowgraph.status.document import JSON
from flowgraph.status.flow_report import flow_output
from flowgraph.status.started_days import day_counted
from flowgraph.status.terminal import Height, Width, no_terminal
from flowgraph.status.timed import timed
from flowgraph.status.watch import Wait
from flowgraph.store.store import OpenStore, Store, open_files
from flowgraph.tracker.port import OpenTracker
from flowgraph.watch_shell import Write, watch_frames

__all__ = [
    "Store",
    "open_files",
    "open_git",
    "read_config",
    "record_named",
    "run",
    "run_gate",
    "run_quiet",
]


def run(
    argv: Sequence[str],
    cwd: Path,
    is_dir: IsDir,
    write: Write,
    write_error: Write,
    *,
    open_store: OpenStore,
    open_git: OpenGit,
    now: Now,
    width: Width = no_terminal,
    height: Height = no_terminal,
    wait: Wait = no_wait,
    load_config: LoadConfig = no_config,
    run_gate: RunGate = no_gate,
    run_check: RunGate = no_check,
    run_red: RunGate = no_red,
    make_dir: MakeDir = no_dir,
    remove_dir: RemoveDir = no_removal,
    find_named: FindNamed = no_name,
    lock_record: LockRecord = no_lock,
    seed: Seed = no_seed,
    serve: Serve = no_serve,
    version: Callable[[], str] = no_version,
    open_tracker: OpenTracker = no_tracker,
) -> int:
    """Read the arguments, locate the record in cwd, run the command and return the exit status.

    The record is the --dir given, else the folder find_named names, else `.fgraph/` or `fgraph/`.
    The help option needs no record, after a command as alone: it prints the help of the command the
    arguments name; so does init, which makes the record through make_dir, removes it again through
    remove_dir when git refuses its commit, and fails with 2 where one is held. Every other call
    fails with 2 when there is no record or a --dir holds none. A write finds the git work tree of
    the record through open_git and is committed there. Run in the worktree of a work item, status
    and watch read the record of main; every other command reads the record it is run on. Status
    lines are cut to the terminal width, if any. A command that answers by its exit status, scope,
    ends with it. Watch writes its frames as it goes, each cut to the terminal height too, and waits
    between two by wait, which by default returns at once; it exits with 0 once its count is written
    or Ctrl-C ends it. Flow writes the work items completed per week and the cycle time of the last
    completed ones, read at the clock, and a count below 1 or another format fails with 2. The
    configuration of the record is read through load_config before any command runs, the defaults by
    default; one that is refused fails with 2, whatever the command, and so does a record whose
    relation names nothing or closes a cycle, checked as the worktrees compose it. A landing runs
    the gate of the configuration through run_gate, given to a run that lands under one: the default
    runs none. The complete of a Task that holds a check runs it through run_check, given to a run
    that completes one: the default runs none and refuses to, like the gate; its red run at the
    parent of the first work commit, the test files taken from the commit, goes through run_red,
    silent, and refuses to run by default as well. The rows of a started work item say, through
    `aged`, that their branch is older than `development.branch_max`: said, never refused. The rows
    of status as JSON, and of status with --times, hold the times of their flow through `timed`; the
    rows of status and watch hold the days since their start through `day_counted`; the short
    document, watch and the rest do not. A write takes the lock of its record through lock_record
    before it reads, the default takes none, and a write not given it in time fails with 2. tracker
    push creates the counterparts through open_tracker, which refuses by default. mcp, seed and
    --version need no record: mcp serves the commands as tools through serve, seed builds a
    throwaway one through seed, --version answers through version, the version of the wheel; each
    default serves, builds or reads none. Handed open_files itself, a call opens every store with
    one memo of make_memo, so a file is parsed once; the call of a tool of mcp is a run, with a memo
    of its own. Any other open_store, as a fake, is used as given.
    """
    if open_store is open_files:
        open_store = partial(open_files, parse=make_memo())
    command_line = build_command_line()
    parser = command_line.parser
    asked = help_asked(argv, command_line)
    if asked is not None:
        write(asked)
        return 0
    args = ids_read(parser.parse_args(argv))
    if args.version_asked:
        write(f"fgraph {version()}\n")
        return 0
    if args.command == "init":
        try:
            made = init_record(
                cwd, args.dir, is_dir, make_dir, remove_dir, open_store, open_git, find_named
            )
        except REFUSED as error:
            write_error(f"{parser.format_usage()}fgraph: error: {error}\n")
            return 2
        write(made.out)
        if made.warning:
            write_error(made.warning)
        return 0
    if args.command == "seed":
        return seed_said(args, cwd, seed, write, write_error, parser.format_usage())
    if args.command == "mcp":
        return serve()
    match locate(cwd, args.dir, is_dir, find_named):
        case Given(located) if not open_store(located).holds_record():
            write_error(f"{parser.format_usage()}fgraph: error: {why_no_record(located)}\n")
            return 2
        case Found(located) | Given(located):
            path = read_record(args.command, located, open_git)
            store = within(
                across_worktrees(open_store(path), path, open_git, open_store),
                partial(scope_in, path, open_git),
                partial(worktree_of_item, path, open_git),
            )
            held = partial(held_elsewhere, path, open_git, open_store)
            adds_task = args.command == "add" and args.kind == "task"
            holding = lock_across(lock_record, path, open_git) if adds_task else lock_record(path)
            try:
                with holding if takes_lock(args) else nullcontext():
                    config = load_config(path)
                    store = aged(store, config.development, now)
                    if args.command in ("status", "watch"):
                        store = day_counted(store, config.limits.started, now)
                    if args.command == "status" and (
                        (args.format == JSON and not args.short) or args.times
                    ):
                        store = timed(store, now)
                    check_relations(path, store, held)
                    if args.command == "watch":
                        watch_frames(args, store, write, wait, width, height, config, now, path)
                        return 0
                    if args.command == "flow":
                        write(flow_output(store, now(), args.weeks, args.last, args.format))
                        return 0
                    said = command_said(
                        args,
                        store,
                        now,
                        path,
                        open_git,
                        width,
                        config,
                        run_gate,
                        cwd,
                        run_check,
                        run_red,
                        open_tracker,
                    )
            except REFUSED as error:
                store.restore_files()
                write_error(f"{parser.format_usage()}fgraph: error: {error}\n")
                return 2
            if said is None:
                write(parser.format_help())
                write(f"record: {path}\n")
                return 0
            if args.command == "add":
                said = replace(said, warning=said.warning + add_warnings(args, config, said.out))
            if args.command == "start":
                warned = passing_warning(said.out, store, path, open_git, cwd, config, run_red)
                said = replace(said, warning=said.warning + warned)
            write(said.out)
            if said.warning:
                write_error(said.warning)
            return said.status
        case NotFound() | GivenMissing() | NamedMissing() as missing:
            write_error(f"{parser.format_usage()}fgraph: error: {why_missing(missing)}\n")
            return 2
        case _ as unreachable:
            assert_never(unreachable)


if __name__ == "__main__":
    # `python -m flowgraph.cli` runs the entry point, imported by name (no cycle).
    importlib.import_module("flowgraph.entry").main()
