"""The parser of terms: the names it lists alone and the format it prints."""

import argparse

from flowgraph.across.term_document import TermsFormat
from flowgraph.parser.base import Commands, new_command
from flowgraph.term.category import CATEGORIES


def terms_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of terms, which lists every term of the record, or only the names given."""
    terms = new_command(commands, "terms", "list the terms of the record with their meanings")
    terms.add_argument(
        "names",
        nargs="*",
        metavar="NAME",
        help="list the term of that name alone, once per name; every term of the record for none",
    )
    terms.add_argument(
        "--format",
        default=TermsFormat.TEXT,
        metavar="FORMAT",
        help=(
            f"the format it prints: {TermsFormat.TEXT}, the default, {TermsFormat.JSON} "
            f"or {TermsFormat.MERMAID}"
        ),
    )
    terms.add_argument(
        "--category",
        choices=CATEGORIES,
        help="list the terms of that category alone: " + ", ".join(CATEGORIES),
    )
    return terms
