"""The parser of about: the ids it lists the links of, its format and what it reads through."""

import argparse

from flowgraph.output_format import OutputFormat
from flowgraph.parser.base import Commands, new_command


def about_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of about, which lists the links of a work item, a Feature, a term or a file."""
    about = new_command(
        commands, "about", "list the links of a work item, a Feature, a term or a file, by relation"
    )
    about.add_argument(
        "id",
        metavar="ID",
        nargs="*",
        help="the id of the work item or of the Feature, the name of the term or the path of "
        "the file; several, with --through, give the lines of them all; none, with --domains",
    )
    # The command refuses a call with no id and no --domains through its own parser, which names
    # the id as it did while the id was required.
    about.set_defaults(usage_error=about.error)
    about.add_argument(
        "--format",
        default=OutputFormat.TEXT,
        metavar="FORMAT",
        help=f"the format it prints: {OutputFormat.TEXT}, the default, or {OutputFormat.JSON}",
    )
    reads = about.add_mutually_exclusive_group()
    reads.add_argument(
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
    reads.add_argument(
        "--domains",
        action="store_true",
        help="list in place of the links, of a term, each domain of the regions of the key "
        "about.regions that holds a home of it: the path of the domain, the file or folder named "
        "after the term, the class named after it with its fields in order, its states with the "
        "command that runs each, what relates it to another term by a function or a field, and a "
        "folder of text as its own domain; read from the files git tracks, the first 10 domains "
        "listed and the rest folded to a count; with no ID, every shape of two "
        "or more fields that two domains hold under different names, the classes that hold it "
        "with their domain, file and term, the first 10 shapes listed and the rest folded to a "
        "count; a file or folder the key about.exclude lists, and what is under it, is read by "
        "neither",
    )
    return about
