"""The parser of about: the ids it lists the links of, its format and what it reads through."""

import argparse

from flowgraph.about import document as about_document
from flowgraph.parser.base import Commands, new_command


def about_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of about, which lists the links of a work item, a Feature, a term or a file."""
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
        help="list in place of the links, of a term, each domain of the source region that holds "
        "a home of it: the path of the domain, the file or folder named after the term, and the "
        "class named after it with its fields in order; read from the files git tracks, the "
        "first 10 domains listed and the rest folded to a count",
    )
    return about
