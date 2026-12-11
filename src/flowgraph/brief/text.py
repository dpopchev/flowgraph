"""The text of the brief of a work item: the text of fgraph show, then its sections."""

from datetime import UTC, tzinfo

from flowgraph.across.knowledge_governed import governed_text
from flowgraph.brief.model import Brief, FeatureBrief, Superseded, TermLine
from flowgraph.knowledge import line_text, superseded_text, zoned_day
from flowgraph.status.field import field_line
from flowgraph.status.show import show_text


def _worktree(branch: str | None, worktree: str | None) -> str:
    """The branch and the worktree under their heading; empty for a work item with no branch."""
    if branch is None:
        return ""
    path = "" if worktree is None else f"  path         {worktree}\n"
    return f"Worktree\n  branch       {branch}\n{path}"


def _feature(feature: FeatureBrief | None, zone: tzinfo) -> str:
    """The Feature under its heading: its line, its description and its knowledge lines."""
    if feature is None:
        return ""
    described = field_line("description", feature.description) if feature.description else ""
    heading = f"  Knowledge ({len(feature.knowledge)})\n" if feature.knowledge else ""
    lines = "".join(
        f"    {line_text(feature.id, place, line, zone)}{superseded_text(line.superseded_by)}\n"
        for place, line in enumerate(feature.knowledge, 1)
    )
    return (
        f"Feature\n  {feature.id}  {feature.bucket}  {feature.title}\n{described}{heading}{lines}"
    )


def _terms(terms: tuple[TermLine, ...]) -> str:
    """The terms under their heading, each with its meaning; empty for none."""
    if not terms:
        return ""
    return f"Terms ({len(terms)})\n" + "".join(f"  {term.name}  {term.meaning}\n" for term in terms)


def _superseded(superseded: tuple[Superseded, ...], zone: tzinfo) -> str:
    """The lines superseded since the start under their heading; empty for none."""
    if not superseded:
        return ""
    return "Superseded since its start\n" + "".join(
        f"  {each.old} superseded by {each.new} on {zoned_day(each.noted, zone)}\n"
        for each in superseded
    )


def brief_text(brief: Brief, zone: tzinfo = UTC) -> str:
    """The text of fgraph show of the work item, then its worktree, Feature, governing lines, those
    superseded since the start (Superseded since its start), terms.

    A section with nothing in it is left out, so a brief with nothing beside its work item is
    exactly the text of fgraph show. Every day is in the zone.
    """
    worktree = None if brief.worktree is None else str(brief.worktree)
    return "".join(
        [
            show_text(brief.detail, zone),
            _worktree(brief.branch, worktree),
            _feature(brief.feature, zone),
            governed_text(brief.governed_by, zone),
            _superseded(brief.superseded, zone),
            _terms(brief.terms),
        ]
    )
