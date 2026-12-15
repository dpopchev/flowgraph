"""The warning of an add of a term of the process: one line naming what it cannot be."""

from flowgraph.term.process import TermOf, term_of

LINE = (
    "fgraph: warning: {} is a term of the process: it cannot be removed or renamed, "
    "and it stays on the side of the process\n"
)


def process_term_warning(kind: str, name: str, out: str) -> str:
    """The warning line for an add of a term of the process, its name read from the output out.

    It is "" for an add of any other kind, for a term of the project, and when out holds no
    added line.
    """
    if kind != "term" or term_of(name) is not TermOf.PROCESS:
        return ""
    for line in out.splitlines():
        if line.startswith("added "):
            return LINE.format(line.removeprefix("added "))
    return ""
