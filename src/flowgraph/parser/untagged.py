"""The warning of an add of a work item given no term: one line naming the amend that tags it."""

from enum import StrEnum

LINE = "fgraph: warning: {} is about no term: tag it with fgraph amend {} --about TERM\n"


class WorkKind(StrEnum):
    """The kinds of an add that take a term: a Story, an Upkeep, a Bug, a Spike, a Risk, a Feature.

    A Risk is warned of since fgraph amend takes it (S-0326).
    """

    STORY = "story"
    UPKEEP = "upkeep"
    BUG = "bug"
    SPIKE = "spike"
    RISK = "risk"
    FEATURE = "feature"


def untagged_warning(kind: str, about: list[str] | None, out: str) -> str:
    """The warning line for an add of kind given no term, its ID read from the output out."""
    if about or kind not in WorkKind:
        return ""
    for line in out.splitlines():
        if line.startswith("added "):
            item = line.removeprefix("added ")
            return LINE.format(item, item)
    return ""
