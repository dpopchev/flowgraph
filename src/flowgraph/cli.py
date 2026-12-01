"""The `fgraph` command line: it locates the record and runs the command on it.

Without a command it shows the help menu and names the record. The command the arguments name
is run on the record by flowgraph.parser.command.
"""

import argparse
import importlib.metadata
import sys
import time
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import assert_never

from flowgraph.development import RunGate, run_gate
from flowgraph.development.branch_age import aged
from flowgraph.development.commit import OpenGit, open_git
from flowgraph.development.config_git import record_named
from flowgraph.development.scope import scope_in, within, worktree_of_item
from flowgraph.development.worktrees import across_worktrees, held_elsewhere, read_record
from flowgraph.mcp.stdio import Serve, serve_stdio
from flowgraph.parser import REFUSED, build_command_line, help_asked
from flowgraph.parser.command import command_said
from flowgraph.parser.ids import ids_read
from flowgraph.parser.locked import takes_lock
from flowgraph.parser.not_given import (
    no_check,
    no_config,
    no_dir,
    no_gate,
    no_lock,
    no_removal,
    no_serve,
    no_version,
    no_wait,
)
from flowgraph.record import (
    Config,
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
from flowgraph.record.init import MakeDir, RemoveDir, init_record
from flowgraph.record.lock import LockRecord, lock_files
from flowgraph.record.store import OpenStore, Store, open_files
from flowgraph.relation.read import check_relations
from flowgraph.status.buckets import shown_buckets
from flowgraph.status.next import start_limit
from flowgraph.status.terminal import Height, Width, no_terminal, terminal_height, terminal_width
from flowgraph.status.tops import tops_asked, tops_of
from flowgraph.status.view import watch_item
from flowgraph.status.watch import Wait, framed, make_pace, watch

__all__ = ["Store", "open_files", "open_git", "read_config", "record_named", "run", "run_gate"]

# Write text to a stream; what it returns is ignored, so a stream's write and a list's append fit.
Write = Callable[[str], object]


def _watch(
    args: argparse.Namespace,
    store: Store,
    write: Write,
    wait: Wait,
    width: Width,
    height: Height,
    config: Config,
) -> None:
    """Write the frames of watch on the record: each what status writes then, read anew.

    A frame is cut to the width and the height the terminal has then and replaces the one
    before it; without a width it is whole and follows it. The configuration sets how many
    lines a frame counts as able to start and the buckets a frame lists. Raises PaceError when
    the seconds or the count asked for are no positive number; no frame is written then.
    """
    pace = make_pace(args.seconds, args.count)
    tops = tops_asked(tops_of(config.status), every=args.all, backlog=args.backlog)
    limit = start_limit(config.development)
    shown = shown_buckets(config.watch)

    def read_frame() -> str:
        return framed(watch_item(store, tops, limit, shown), width(), height())

    watch(read_frame, write, wait, pace)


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
    make_dir: MakeDir = no_dir,
    remove_dir: RemoveDir = no_removal,
    find_named: FindNamed = no_name,
    lock_record: LockRecord = no_lock,
    serve: Serve = no_serve,
    version: Callable[[], str] = no_version,
) -> int:
    """Read the arguments, locate the record in cwd, run the command and return the exit status.

    The record is the --dir given, else the folder find_named names, else `.fgraph/` or `fgraph/`.

    The help option needs no record, after a command as alone: it prints the help of the command the
    arguments name; so does init, which makes the record through make_dir, removes it again through
    remove_dir when git refuses its commit, and fails with 2 where one is held. Every other call
    fails with 2 when there is no record or a --dir holds none. A write finds the git work tree of
    the record through open_git and is committed there. Run in the worktree of a work item, status
    and watch read the record of main, as a run on main does; every other command reads the record
    it is run on. Status lines are cut to the terminal width; without one, as by default, they are
    whole. Watch writes its frames as it goes, each cut to the terminal height too, and waits
    between two by wait, which by default returns at once; it exits with 0 once its count is written
    or Ctrl-C ends it. The configuration of the record is read through load_config before any
    command runs, the defaults by default; one that is refused fails with 2, whatever the command,
    and so does a record whose relation names nothing or closes a cycle, checked as the worktrees
    compose it. A landing runs the gate of the configuration through run_gate, given to a run that
    lands under one: the default runs none. The complete of a Task that holds a check runs it
    through run_check, given to a run that completes one: the default runs none and refuses to, like
    the gate. The rows of a started work item say, through `aged`, that their branch is older than
    `development.branch_max`: said, never refused. A write takes the lock of its record through
    lock_record before it reads, the default takes none, and a write not given it in time fails with
    2. mcp and --version need no record: mcp serves the commands as tools through serve, --version
    answers through version, the version of the wheel; each default serves or reads none.
    """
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
            try:
                with lock_record(path) if takes_lock(args) else nullcontext():
                    config = load_config(path)
                    store = aged(store, config.development, now)
                    check_relations(path, store, held)
                    if args.command == "watch":
                        _watch(args, store, write, wait, width, height, config)
                        return 0
                    said = command_said(
                        args, store, now, path, open_git, width, config, run_gate, cwd, run_check
                    )
            except REFUSED as error:
                write_error(f"{parser.format_usage()}fgraph: error: {error}\n")
                return 2
            if said is None:
                write(parser.format_help())
                write(f"record: {path}\n")
                return 0
            write(said.out)
            if said.warning:
                write_error(said.warning)
            return 0
        case NotFound() | GivenMissing() | NamedMissing() as missing:
            write_error(f"{parser.format_usage()}fgraph: error: {why_missing(missing)}\n")
            return 2
        case _ as unreachable:
            assert_never(unreachable)


def main() -> None:
    """Run the command in the working directory of the process, on its arguments and streams.

    Each write to stdout is flushed, so a frame of watch reaches a pipe as it is written. A call of
    a tool of fgraph mcp is a run on these same effects, given its own two streams.
    """
    fgraph = partial(
        run,
        is_dir=Path.is_dir,
        open_store=open_files,
        open_git=open_git,
        now=lambda: datetime.now(UTC),
        wait=time.sleep,
        load_config=read_config,
        run_gate=run_gate,
        run_check=run_gate,
        make_dir=Path.mkdir,
        remove_dir=Path.rmdir,
        find_named=record_named,
        lock_record=partial(lock_files, wait=time.sleep),
        version=partial(importlib.metadata.version, "flowgraph"),
    )
    sys.exit(
        fgraph(
            sys.argv[1:],
            Path.cwd(),
            write=partial(print, end="", flush=True),
            write_error=sys.stderr.write,
            width=terminal_width,
            height=terminal_height,
            serve=partial(serve_stdio, fgraph),
        )
    )


if __name__ == "__main__":
    main()
