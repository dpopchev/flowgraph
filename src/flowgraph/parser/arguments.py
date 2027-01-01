"""The arguments of the `fgraph` command line: its commands, their options and their help.

Every command prints its own help. A command asked for its help is given without its required
arguments, so the arguments are read for the command they name before argparse parses them.
The commands that read or move an item are built in flowgraph.parser.item_commands; context is
built in flowgraph.parser.context, goal in flowgraph.parser.goal, scope in
flowgraph.parser.scope, commit in flowgraph.parser.commit, hand in flowgraph.parser.hand and
record in flowgraph.parser.record.
"""

import argparse
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from flowgraph.parser.add import add_kinds
from flowgraph.parser.base import HELP, Commands, WholeWordsFormatter, new_command
from flowgraph.parser.commit import commit_command
from flowgraph.parser.context import context_command
from flowgraph.parser.goal import goal_command
from flowgraph.parser.hand import hand_command
from flowgraph.parser.item_commands import item_commands
from flowgraph.parser.record import record_command
from flowgraph.parser.said import SAID
from flowgraph.parser.scope import scope_command
from flowgraph.parser.seed import seed_command
from flowgraph.parser.shortfall import shortfall_command
from flowgraph.parser.tracker import tracker_command

DESCRIPTION = "flowgraph keeps the record of a project's work."

# The options of the command line that take the record directory as their value.
DIR = ("-d", "--dir")

# The path of a command among the commands: `()` the command line, `("add", "story")` a kind,
# `("config", "set")` an action.
CommandPath = tuple[str, ...]


@dataclass(frozen=True)
class CommandLine:
    """The parser of the command line, and the parser of each command under its path."""

    parser: argparse.ArgumentParser
    commands: Mapping[CommandPath, argparse.ArgumentParser]


def _config_actions(actions: Commands) -> dict[str, argparse.ArgumentParser]:
    """The parser of each action `fgraph config` takes, under its name."""
    show = new_command(actions, "show", "list every key of the configuration with its value")
    set_key = new_command(actions, "set", "set one key of the configuration, in its config.toml")
    set_key.add_argument(
        "key", metavar="KEY", help="a key fgraph config show lists, as development.enabled"
    )
    set_key.add_argument("value", metavar="VALUE", help="the value the key takes, as a text")
    unset_key = new_command(
        actions, "unset", "take one key of the configuration back to its default, or none"
    )
    unset_key.add_argument(
        "key", metavar="KEY", help="a key fgraph config show lists, as development.gate"
    )
    return {"show": show, "set": set_key, "unset": unset_key}


@cache
def build_command_line() -> CommandLine:
    """The parser of the command line with its help text, and the parser of every command.

    Built on the first call, the same object after: every run parses with it and none changes it.
    """
    parser = argparse.ArgumentParser(
        prog="fgraph",
        description=DESCRIPTION,
        add_help=False,
        color=False,
        formatter_class=WholeWordsFormatter,
    )
    parser.add_argument(*HELP, action="store_true", help="show this help menu and exit")
    parser.add_argument(
        *DIR,
        type=Path,
        metavar="PATH",
        help="the record directory, instead of the folder git config fgraph.record names, "
        ".fgraph/ or else fgraph/ in this directory",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        dest="version_asked",
        help="print the version of fgraph and exit",
    )
    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    init = new_command(
        commands,
        "init",
        "make the record: at the --dir path, else the folder git config fgraph.record names, "
        "else .fgraph/ in this directory",
        "In a git work tree it adds the line of local/ to the .gitignore at the root of the "
        "repository, once and only where it is not ignored yet, and makes that file when there "
        "is none.",
    )
    add = new_command(commands, "add", "add an item to the record")
    kinds = add_kinds(add.add_subparsers(dest="kind", metavar="KIND", required=True))
    moves = item_commands(commands)
    hand = hand_command(commands)
    commit = commit_command(commands)
    config = new_command(commands, "config", "show the configuration of the record, or set a key")
    actions = _config_actions(config.add_subparsers(dest="action", metavar="ACTION", required=True))
    goal = goal_command(commands)
    scope = scope_command(commands)
    context = context_command(commands)
    shortfall = shortfall_command(commands)
    sync = new_command(
        commands, "sync", "merge main into the branch of a started work item, run in its worktree"
    )
    seed = seed_command(commands)
    delivery = new_command(commands, "delivery", "print what each command of the record runs")
    tracker, tracker_actions = tracker_command(commands)
    record, record_actions = record_command(commands)
    mcp = new_command(
        commands, "mcp", "serve the commands of fgraph as tools over stdio, to an agent session"
    )
    paths = {
        (): parser,
        ("init",): init,
        ("add",): add,
        **{("add", name): kind for name, kind in kinds.items()},
        **{(name,): move for name, move in moves.items()},
        ("hand",): hand,
        ("commit",): commit,
        ("config",): config,
        **{("config", name): action for name, action in actions.items()},
        ("goal",): goal,
        ("scope",): scope,
        ("context",): context,
        ("shortfall",): shortfall,
        ("sync",): sync,
        ("tracker",): tracker,
        **{("tracker", name): action for name, action in tracker_actions.items()},
        ("record",): record,
        **{("record", name): action for name, action in record_actions.items()},
        ("mcp",): mcp,
        ("seed",): seed,
        ("delivery",): delivery,
    }
    for path, text in SAID.items():
        paths[path].description = text
    return CommandLine(parser, paths)


def command_path(argv: Sequence[str], commands: Collection[CommandPath]) -> CommandPath:
    """The command the arguments name, as its path among the commands.

    The value of the record directory before the command, and every option, is passed over; the
    first word that names no command ends the path, since it is an argument of the command.
    """
    path: CommandPath = ()
    words = iter(argv)
    for word in words:
        if word in DIR and not path:
            next(words, None)
        elif word.startswith("-"):
            continue
        elif (*path, word) in commands:
            path = (*path, word)
        else:
            break
    return path


def help_asked(argv: Sequence[str], command_line: CommandLine) -> str | None:
    """The help the arguments ask for, that of the command they name; None when they ask none."""
    if not any(word in HELP for word in argv):
        return None
    return command_line.commands[command_path(argv, command_line.commands)].format_help()
