"""The parser of each command that reads or moves an item: all but add, config, goal and hand."""

import argparse

from flowgraph.about import document as about_document
from flowgraph.graph import JSON
from flowgraph.parser.amend import amend_command
from flowgraph.parser.base import Commands, new_command
from flowgraph.parser.board import add_board
from flowgraph.parser.brief import brief_command
from flowgraph.parser.flow import flow_command
from flowgraph.parser.knowledge import knowledge_command, note_command
from flowgraph.parser.start import start_command
from flowgraph.parser.terms import terms_command
from flowgraph.status import document, show_document
from flowgraph.term import KINDS

# The seconds watch waits between two frames, unless others are given.
EVERY = 5

# The answers to a hypothesis a Spike is completed with.
ANSWERS = ("yes", "no")


def _add_decision_line(command: argparse.ArgumentParser) -> None:
    """Add the --about and --governs that tag the line of the decision of a Spike."""
    command.add_argument(
        "--about", action="append", metavar="TERM", help="a term the decision is about, of a Spike"
    )
    command.add_argument(
        "--governs",
        action="append",
        metavar="PATH",
        help="a file the decision governs, of a Spike; once per file",
    )


def item_commands(commands: Commands) -> dict[str, argparse.ArgumentParser]:
    """The parser of each command that reads or moves an item of the record, under its name."""
    amend = amend_command(commands)
    show = new_command(commands, "show", "show a work item with its Tasks, a Feature or a term")
    show.add_argument(
        "id",
        metavar="ID",
        help="the id of the work item or of the Feature, or the name of the term",
    )
    show.add_argument(
        "--format",
        default=show_document.TEXT,
        metavar="FORMAT",
        help=f"the format it prints: {show_document.TEXT}, the default, or {show_document.JSON}",
    )
    about = new_command(
        commands, "about", "list the links of a work item, a Feature, a term or a file, by relation"
    )
    about.add_argument(
        "id",
        metavar="ID",
        nargs="+",
        help="the id of the work item or of the Feature, the name of the term or the path of "
        "the file; several, with --through, give the lines of them all",
    )
    about.add_argument(
        "--format",
        default=about_document.TEXT,
        metavar="FORMAT",
        help=f"the format it prints: {about_document.TEXT}, the default, or {about_document.JSON}",
    )
    about.add_argument(
        "--through",
        action="store_true",
        help="list in place of the links what is reached through several edges: of a work item, "
        "every work item it waits for through depends on; of the ref of a knowledge line, the "
        "files it governs, the lines that supersede it and the started work items whose Tasks "
        "name those files; of a file, the live lines that are not open that govern it and every "
        "term they reach through is a and part of; of a term, the live lines that are not open "
        "about it and about each term it is a kind of or part of, the files they govern and the "
        "work items not completed that are about it or whose Tasks name those files",
    )
    brief = brief_command(commands)
    start = start_command(commands)
    block = new_command(commands, "block", "block a started work item, Task or Feature")
    block.add_argument("id", metavar="ID", help="the id of the work item, Task or Feature")
    block.add_argument("--reason", required=True, metavar="TEXT", help="why it cannot go on")
    block.add_argument(
        "--waiting-on", required=True, metavar="TEXT", help="who or what it waits on"
    )
    unblock = new_command(commands, "unblock", "take a blocked work item, Task or Feature back")
    unblock.add_argument("id", metavar="ID", help="the id of the work item, Task or Feature")
    complete = new_command(
        commands, "complete", "complete a work item or a Task of it, or a Feature left done"
    )
    complete.add_argument(
        "id", metavar="ID", help="the id of the work item, of the Task or of the Feature"
    )
    complete.add_argument(
        "--commit",
        metavar="SHA",
        help="the commit that holds its work: needed with the development on, optional with it off",
    )
    complete.add_argument(
        "--decision", metavar="TEXT", help="what answers the hypothesis, of a Spike"
    )
    complete.add_argument(
        "--answer", choices=ANSWERS, help="the yes or no of the hypothesis, of a Spike"
    )
    _add_decision_line(complete)
    land = new_command(
        commands,
        "land",
        "land a started work item on main: merge its branch, run its gate and complete it",
    )
    land.add_argument("id", metavar="ID", help="the id of the work item")
    land.add_argument(
        "--message",
        metavar="TEXT",
        help="the message of the commit the landing makes: needed by merge-commit and by squash",
    )
    land.add_argument(
        "--approved",
        action="store_true",
        help="the developer approved the landing: needed under development.approver = developer",
    )
    land.add_argument("--decision", metavar="TEXT", help="what answers the hypothesis, of a Spike")
    land.add_argument(
        "--answer", choices=ANSWERS, help="the yes or no of the hypothesis, of a Spike"
    )
    _add_decision_line(land)
    remove = new_command(
        commands,
        "remove",
        "remove a work item, a Task or a Feature, kept with its reason, or a term",
    )
    remove.add_argument(
        "id", metavar="ID", help="the id of the work item, Task or Feature, or the name of a term"
    )
    remove.add_argument("--reason", metavar="TEXT", help="why it is removed")
    remove.add_argument(
        "--superseded-by",
        metavar="ID",
        help="the work item that supersedes it, in place of the reason or beside it",
    )
    note = note_command(commands)
    verify = new_command(
        commands, "verify", "keep the answer of the closing of a completed Story, Bug or Upkeep"
    )
    verify.add_argument("id", metavar="ID", help="the id of the completed work item")
    answers = verify.add_mutually_exclusive_group(required=True)
    answers.add_argument(
        "--yes", metavar="TEXT", help="the criterion holds on main: what the run of it printed"
    )
    answers.add_argument(
        "--no",
        metavar="TEXT",
        help="it does not hold: what the run printed, the observed of the Bug it files",
    )
    release = new_command(
        commands, "release", "tag the head of main with its next v* version, annotated"
    )
    release.add_argument(
        "--version",
        metavar="VERSION",
        help="the version to tag, as v1.0.0, instead of the next one the completed work names",
    )
    knowledge = knowledge_command(commands)
    terms = terms_command(commands)
    graph = new_command(commands, "graph", "print the nodes and typed edges of the record")
    graph.add_argument(
        "--format",
        default=JSON,
        metavar="FORMAT",
        help=f"the format it prints: {JSON}, the default",
    )
    relate = new_command(commands, "relate", "relate a term to another: is-a or part-of")
    relate.add_argument("first", metavar="TERM", help="the term that is a kind or a part")
    relate.add_argument("kind", metavar="KIND", help=f"the kind of relation: {' or '.join(KINDS)}")
    relate.add_argument("second", metavar="TERM", help="the term it is a kind of or part of")
    relate.add_argument(
        "--remove", action="store_true", help="take the relation back; both terms stand"
    )
    reorder = new_command(
        commands, "reorder", "put a work item or a Feature of the Backlog before another"
    )
    reorder.add_argument(
        "id", metavar="ID", help="the id of the work item or of the Feature to move"
    )
    reorder.add_argument(
        "--before",
        required=True,
        metavar="ID",
        help="the work item or the Feature it is listed right above",
    )
    status = new_command(commands, "status", "list the items of the record by bucket")
    status.add_argument(
        "--all",
        action="store_true",
        help="list every item of every heading, instead of the top of each; "
        f"{document.JSON} lists every item whether or not it is given",
    )
    status.add_argument("--backlog", action="store_true", help="list the whole Backlog")
    status.add_argument(
        "--format",
        default=document.TEXT,
        metavar="FORMAT",
        help=f"the format it prints: {document.TEXT}, the default, or {document.JSON}",
    )
    status.add_argument(
        "--short",
        action="store_true",
        help=f"with {document.JSON}, list the top of each heading and leave the Tasks out; "
        f"{document.TEXT} lists the top of each anyway",
    )
    status.add_argument(
        "--times",
        action="store_true",
        help="list the lead time, the cycle time and the held share of each work item "
        "in progress and completed, on a line below it",
    )
    watch = new_command(
        commands, "watch", "follow the record live: redraw its status every interval"
    )
    watch.add_argument(
        "-n",
        dest="seconds",
        type=float,
        default=EVERY,
        metavar="SECS",
        help=f"the seconds between two frames, instead of {EVERY}",
    )
    watch.add_argument(
        "--count", type=int, metavar="N", help="end after that many frames, instead of at Ctrl-C"
    )
    watch.add_argument(
        "--all",
        action="store_true",
        help="list every item of every heading, instead of the top of each",
    )
    watch.add_argument("--backlog", action="store_true", help="list the whole Backlog")
    add_board(status, watch)
    return {
        "amend": amend,
        "show": show,
        "about": about,
        "brief": brief,
        "start": start,
        "block": block,
        "unblock": unblock,
        "complete": complete,
        "land": land,
        "remove": remove,
        "note": note,
        "verify": verify,
        "release": release,
        "knowledge": knowledge,
        "terms": terms,
        "flow": flow_command(commands),
        "graph": graph,
        "relate": relate,
        "reorder": reorder,
        "status": status,
        "watch": watch,
    }
