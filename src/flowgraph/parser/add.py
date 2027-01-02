"""The parser of each kind of item `fgraph add` takes: a Story, a Task, an Upkeep, a Bug, a Spike,
a Risk, a Feature and a term."""

import argparse

from flowgraph.parser.base import Commands, WholeWordsFormatter, new_command
from flowgraph.parser.case import case_split
from flowgraph.parser.renamed import refuse_renamed
from flowgraph.work_kind import WorkKind


def _risk(kinds: Commands) -> argparse.ArgumentParser:
    """The parser of the add of a Risk; the relations it does not take are left unset."""
    risk = new_command(
        kinds,
        WorkKind.RISK,
        "an event that may happen, with what shows it, what it costs and the plan",
    )
    risk.add_argument("title", metavar="TITLE", help="the event that may happen")
    risk.add_argument(
        "--trigger", required=True, metavar="TEXT", help="what is observed when it happens"
    )
    risk.add_argument(
        "--impact", required=True, metavar="TEXT", help="what it costs once it happens"
    )
    risk.add_argument(
        "--response", metavar="TEXT", help="what is planned for it while it is open; optional"
    )
    risk.set_defaults(realizes=None, amends=None, external_name=None)
    return risk


def add_kinds(kinds: Commands) -> dict[str, argparse.ArgumentParser]:
    """The parser of each kind of item `fgraph add` takes, under its name."""
    story = new_command(
        kinds,
        WorkKind.STORY,
        "new behavior, with its Given / When and its Then, its invariants or its cases",
    )
    story.add_argument("title", metavar="TITLE", help="what is true once the Story is completed")
    story.add_argument("--given", required=True, metavar="STATE", help="the initial state")
    story.add_argument("--when", required=True, metavar="ACTION", help="the action")
    refuse_renamed(story, "--rule", "--invariant")
    then = story.add_mutually_exclusive_group(required=True)
    then.add_argument("--then", metavar="STATE", help="the expected state")
    then.add_argument(
        "--invariant",
        action="append",
        metavar="INVARIANT",
        help="an invariant that holds after the action, in place of --then; once per invariant, "
        "2 or more",
    )
    then.add_argument(
        "--case",
        action="append",
        type=case_split,
        metavar="INPUT=>OUTPUT",
        help="a case, an input and its output, in place of --then; once per case, 2 or more",
    )
    task = new_command(kinds, "task", "a deliverable of a work item, with its output")
    task.add_argument(
        "title",
        metavar="TITLE",
        help="an action verb and its work object, with no arrow or target state; "
        "its result is written in --output",
    )
    task.add_argument(
        "--parent", required=True, metavar="ID", help="the work item it is written for"
    )
    task.add_argument(
        "--output",
        required=True,
        metavar="TEXT",
        help="the expected output: the result of the Task, written once here",
    )
    task.add_argument(
        "--check",
        metavar="COMMAND",
        help="the command that checks the Task; needed with the development on, refused off,"
        " not for the Task of a Spike",
    )
    task.add_argument(
        "--guard",
        action="store_true",
        help="its check is meant to pass on its first run, so fgraph complete asks no red of it",
    )
    upkeep = new_command(
        kinds, WorkKind.UPKEEP, "work that keeps a behavior, with its one Given / When / Then"
    )
    upkeep.add_argument("title", metavar="TITLE", help="what is true once it is completed")
    upkeep.add_argument("--given", required=True, metavar="STATE", help="the initial state")
    upkeep.add_argument("--when", required=True, metavar="ACTION", help="the action that runs")
    refuse_renamed(upkeep, "--rule", "--invariant")
    then_upkeep = upkeep.add_mutually_exclusive_group(required=True)
    then_upkeep.add_argument("--then", metavar="STATE", help="what still holds")
    then_upkeep.add_argument(
        "--invariant",
        action="append",
        metavar="INVARIANT",
        help="an invariant that holds after the action, in place of --then; once per invariant, "
        "2 or more",
    )
    then_upkeep.add_argument(
        "--case",
        action="append",
        type=case_split,
        metavar="INPUT=>OUTPUT",
        help="a case, an input and its output, in place of --then; once per case, 2 or more",
    )
    bug = new_command(
        kinds, WorkKind.BUG, "a behavior that fails, with what is observed and what is expected"
    )
    bug.add_argument("title", metavar="TITLE", help="what is true once the Bug is completed")
    bug.add_argument("--observed", required=True, metavar="TEXT", help="what happens")
    bug.add_argument("--expected", required=True, metavar="TEXT", help="what we wish to see")
    reproduced = bug.add_mutually_exclusive_group(required=True)
    reproduced.add_argument(
        "--steps",
        metavar="TEXT",
        help="the commands that reproduce it from an empty repository",
    )
    reproduced.add_argument(
        "--test",
        metavar="ID",
        help="in place of --steps, the id of a test that fails, as PATH::NAME on one line",
    )
    bug.add_argument(
        "--seen-on",
        required=True,
        metavar="TEXT",
        help="what it was seen on: a version (0.58.0, v0.58.0 or fgraph 0.58.0) or a commit sha "
        "of 7 to 40 hex digits",
    )
    spike = new_command(
        kinds,
        WorkKind.SPIKE,
        "a question to answer, with its hypothesis or the options it compares",
    )
    spike.add_argument("title", metavar="TITLE", help="what is settled once it is completed")
    question = spike.add_mutually_exclusive_group(required=True)
    question.add_argument("--hypothesis", metavar="TEXT", help="a yes/no question")
    question.add_argument(
        "--option",
        action="append",
        metavar="TEXT",
        help="an option compared, in place of --hypothesis; once per option, 2 or more",
    )
    spike.add_argument(
        "--measure",
        action="append",
        metavar="TEXT",
        help="what the options are compared on, with --option; once per measure, 1 or more",
    )
    risk = _risk(kinds)
    for kind in (story, upkeep, bug, spike, risk):
        kind.add_argument(
            "--parent", metavar="ID", help="the Feature it is under; it stands alone without one"
        )
        if kind is not risk:
            kind.add_argument(
                "--realizes",
                metavar="N",
                help="the criterion of its Feature it realizes, by its place from 1; none without "
                "it",
            )
        kind.add_argument(
            "--complexity",
            metavar="WORD",
            help="low, medium or high, read by the one who hands it to an agent; none by default",
        )
        kind.add_argument(
            "--depends-on",
            action="append",
            metavar="ID",
            help="a work item it waits for, which must be completed before it starts; once per id",
        )
        kind.add_argument(
            "--filed-during",
            metavar="ID",
            help="the work item it was found during; it does not change after the add",
        )
        if kind is not risk:
            kind.add_argument(
                "--amends",
                metavar="ID",
                help="the completed work item whose landed behavior it changes; once, at the add",
            )
    feature = new_command(
        kinds, WorkKind.FEATURE, "a bigger outcome that groups work items, with its criteria"
    )
    feature.add_argument("title", metavar="TITLE", help="what is true once it is completed")
    feature.add_argument(
        "--criterion",
        required=True,
        action="append",
        metavar="TEXT",
        help="what the user experiences; give it once per criterion",
    )
    term = new_command(
        kinds,
        "term",
        "a word of the project, with what it means",
        "A term is written on main alone. A call on the branch of a work item, wi/ID-slug, is "
        "refused: the term is added from the checkout of main.",
    )
    term.formatter_class = WholeWordsFormatter
    term.add_argument("name", metavar="NAME", help="lowercase words joined by -; it is its id")
    term.add_argument("--means", required=True, metavar="TEXT", help="what the term means")
    made = {
        WorkKind.STORY: story,
        "task": task,
        WorkKind.UPKEEP: upkeep,
        WorkKind.BUG: bug,
        WorkKind.SPIKE: spike,
        WorkKind.RISK: risk,
        WorkKind.FEATURE: feature,
    }
    for kind in (story, upkeep, bug, spike, risk, feature):
        if kind is not risk:
            kind.add_argument(
                "--external-name",
                metavar="NAME",
                help="the name its counterpart in the tracker has, as AB#123; fgraph amend "
                "replaces it",
            )
        kind.add_argument(
            "--about", action="append", metavar="TERM", help="a term it is about; once per term"
        )
    for kind in made.values():
        kind.add_argument(
            "--description",
            default="",
            metavar="TEXT",
            help="a Spike's description holds a line falsified by: and a line budget:, each on its "
            "own line, or it is refused; free text, optional, for the others"
            if kind is spike
            else "free text, optional",
        )
    return {**made, "term": term}
