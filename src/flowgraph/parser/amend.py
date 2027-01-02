"""The parser of amend: the item whose parts are rewritten and each part by its own option."""

import argparse

from flowgraph.parser.base import Commands, new_command
from flowgraph.parser.case import case_split
from flowgraph.parser.renamed import refuse_renamed
from flowgraph.side import SIDES
from flowgraph.term.category import CATEGORIES, TAKEN_BACK

# The options of amend, by the name of their destination, that a term is not amended by.
BESIDE_MEANS = (
    "title",
    "description",
    "output",
    "check",
    "guard",
    "complexity",
    "criterion",
    "given",
    "when",
    "then",
    "invariant",
    "case",
    "observed",
    "expected",
    "steps",
    "seen_on",
    "test",
    "hypothesis",
    "option",
    "measure",
    "parent",
    "realizes",
    "depends_on",
    "about",
    "deviation",
    "name",
    "category",
    "external_name",
)


def amend_command(commands: Commands) -> argparse.ArgumentParser:
    """The parser of amend, which rewrites parts of a work item, a Feature or a Task.

    One in Backlog, or a started work item, Feature or Task with its deviation.
    """
    amend = new_command(
        commands,
        "amend",
        "rewrite parts of a work item, a Feature or a Task: in Backlog, or started with its"
        " deviation",
    )
    amend.add_argument(
        "id", metavar="ID", help="the id of the work item, of the Feature or of the Task"
    )
    amend.add_argument("--title", metavar="TEXT", help="what is true once it is completed")
    amend.add_argument(
        "--description",
        metavar="TEXT",
        help="free text; a blank one clears it, but a Spike's holds its falsified by: and "
        "budget: lines",
    )
    amend.add_argument("--output", metavar="TEXT", help="the expected output, of a Task")
    amend.add_argument(
        "--check",
        metavar="COMMAND",
        help="the command that checks it, of a Task; refused with the development off,"
        " and for the Task of a Spike",
    )
    amend.add_argument(
        "--guard",
        action="store_const",
        const=True,
        default=None,
        help="the check is meant to pass on its first run, of a Task in Backlog or started",
    )
    amend.add_argument("--complexity", metavar="WORD", help="low, medium or high, in Backlog alone")
    amend.add_argument(
        "--criterion",
        action="append",
        metavar="TEXT",
        help="what the user experiences, of a Feature; once per criterion, in place of its own",
    )
    amend.add_argument("--given", metavar="STATE", help="the initial state")
    amend.add_argument("--when", metavar="ACTION", help="the action")
    refuse_renamed(amend, "--rule", "--invariant")
    then = amend.add_mutually_exclusive_group()
    then.add_argument(
        "--then", metavar="STATE", help="the expected state; turns invariants or cases back"
    )
    then.add_argument(
        "--invariant",
        action="append",
        metavar="INVARIANT",
        help="an invariant that holds after the action, in place of the Then; once per "
        "invariant, 2 or more",
    )
    then.add_argument(
        "--case",
        action="append",
        type=case_split,
        metavar="INPUT=>OUTPUT",
        help="a case, an input and its output, in place of the Then; once per case, 2 or more",
    )
    amend.add_argument("--observed", metavar="TEXT", help="what happens, of a Bug")
    amend.add_argument("--expected", metavar="TEXT", help="what we wish to see, of a Bug")
    amend.add_argument(
        "--steps",
        metavar="TEXT",
        help="the commands that reproduce it from an empty repository, of a Bug",
    )
    amend.add_argument(
        "--seen-on",
        metavar="TEXT",
        help="what it was seen on, of a Bug: a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a "
        "commit sha of 7 to 40 hex digits; with --steps for one filed before",
    )
    amend.add_argument(
        "--test",
        metavar="ID",
        help="the id of the test that fails, PATH::NAME on one line, of a Bug filed with one",
    )
    amend.add_argument(
        "--trigger", metavar="TEXT", help="what is observed when it happens, of a Risk"
    )
    amend.add_argument("--impact", metavar="TEXT", help="what it costs once it happens, of a Risk")
    amend.add_argument(
        "--response",
        metavar="TEXT",
        help="what is planned for it while it is open, of a Risk; a blank one clears it",
    )
    amend.add_argument("--hypothesis", metavar="TEXT", help="the question, of a Spike")
    amend.add_argument(
        "--option",
        action="append",
        metavar="TEXT",
        help="an option of a Spike, once per option, 2 or more, in place of its question",
    )
    amend.add_argument(
        "--measure",
        action="append",
        metavar="TEXT",
        help="what its options are compared on, once per measure, 1 or more",
    )
    amend.add_argument(
        "--parent", metavar="ID", help="the Feature to put it under, or none to stand alone"
    )
    amend.add_argument("--realizes", metavar="N", help="the criterion it realizes: N or none")
    amend.add_argument(
        "--depends-on",
        action="append",
        metavar="ID",
        help="a work item it waits for, once per id, in place of its own; none takes them away",
    )
    amend.add_argument(
        "--about",
        action="append",
        metavar="TERM",
        help="a term it is about, once per term, in place of its own; none takes them away; with"
        " --external-name, the parts a completed work item takes",
    )
    amend.add_argument(
        "--external-name",
        metavar="NAME",
        help="the name its counterpart in the tracker has, as AB#123, in place of its own; none"
        " takes it away; in every state, of a work item or a Feature",
    )
    amend.add_argument("--means", metavar="TEXT", help="the new meaning, of a term, in place")
    amend.add_argument(
        "--name", metavar="TERM", help="the new name of a term, everything about it following"
    )
    amend.add_argument(
        "--side",
        choices=SIDES,
        help="the side to put a term on, given alone: project or process",
    )
    amend.add_argument(
        "--category",
        choices=(*CATEGORIES, TAKEN_BACK),
        help="the category to give a term, given alone, or none to take it back: "
        + ", ".join(CATEGORIES),
    )
    amend.add_argument(
        "--deviation",
        metavar="TEXT",
        help="the change to what a started item was agreed to do; needed to amend one once"
        " started, kept on it as a line",
    )
    return amend


def means_beside(args: argparse.Namespace) -> tuple[str, ...]:
    """The options of an amend given beside --means, spelled as on the command line."""
    return tuple(
        "--" + each.replace("_", "-") for each in BESIDE_MEANS if getattr(args, each) is not None
    )
