"""The parser of each command that reads or moves an item: all but add, config, goal and hand."""

import argparse

from flowgraph.about import document as about_document
from flowgraph.development.version import Bump
from flowgraph.parser.amend import amend_command
from flowgraph.parser.base import Commands, WholeWordsFormatter, new_command
from flowgraph.parser.board import add_board
from flowgraph.parser.brief import brief_command
from flowgraph.parser.decision_options import add_decision
from flowgraph.parser.flow import flow_command
from flowgraph.parser.graph import graph_command
from flowgraph.parser.knowledge import knowledge_command, note_command, place_command
from flowgraph.parser.land_command import land_command
from flowgraph.parser.start import start_command
from flowgraph.parser.terms import terms_command
from flowgraph.status import document, show_document
from flowgraph.term import KINDS

# The seconds watch waits between two frames, unless others are given.
EVERY = 5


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
        help=(
            "the commit that holds its work: needed with the development on, optional with it off;"
            " the red proof takes the files under development.test_paths from the commit given; a"
            " guard Task that changes no file is completed at a commit that changes no file"
            " outside the record"
        ),
    )
    add_decision(complete)
    land = land_command(commands)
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
    add_decision(remove, spike=False)
    note = note_command(commands)
    place = place_command(commands)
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
        commands,
        "release",
        "tag the head of main with its next v* version, annotated",
        "a Story an earlier release let through with no answer of fgraph verify is named on a "
        "line of its own and does not hold the release",
    )
    tags = release.add_mutually_exclusive_group()
    tags.add_argument("--version", metavar="VERSION", help="the version to tag, as v1.0.0")
    tags.add_argument("--yes", action="store_true", help="tag the version the plan printed")
    for bump in Bump:
        flag, nxt = f"--{bump.value}", f"tag the next {bump.value} version"
        tags.add_argument(flag, dest="bump", action="store_const", const=bump, help=nxt)
    release.add_argument(
        "--approved",
        action="store_true",
        help="the developer approved the release, given on the command line alone: needed to tag "
        "under delivery.approver = developer",
    )
    knowledge = knowledge_command(commands)
    terms = terms_command(commands)
    graph = graph_command(commands)
    relate = new_command(
        commands,
        "relate",
        "relate a term to another: is-a, part-of or a relation declared as a term",
        "A relation is written on main alone. A call on the branch of a work item, wi/ID-slug, is "
        "refused: the relation is added from the checkout of main.",
    )
    relate.formatter_class = WholeWordsFormatter
    relate.add_argument("first", metavar="TERM", help="the term the relation starts from")
    relate.add_argument(
        "kind",
        metavar="KIND",
        help=f"the kind of relation: {', '.join(KINDS)} or a term of the category relation",
    )
    relate.add_argument("second", metavar="TERM", help="the term the relation ends on")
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
    status = new_command(
        commands, "status", "list the items of the record by bucket", "the block of outside items"
    )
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
        "place": place,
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
