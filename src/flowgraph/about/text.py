"""The text of the links fgraph about lists: pure, words what `about/links.py` holds (S-0156)."""

from datetime import UTC, tzinfo

from flowgraph.about.changed import Changed
from flowgraph.about.links import FileLinks, ItemLinks, TermLinks, Touching
from flowgraph.about.model import ModelMember, ModelType
from flowgraph.about.modelled import ModelFile
from flowgraph.across.knowledge_governed import governed_text
from flowgraph.across.knowledge_list import KnowledgeEntry
from flowgraph.knowledge import KnowledgeRow, line_ref, line_text, superseded_text


def item_text(links: ItemLinks, zone: tzinfo = UTC) -> str:
    """The id and the title, then each heading that holds a line, with its count.

    The day of a line is in the zone.
    """
    sections = [
        *(
            (heading, [f"{each.id}  {each.bucket}  {each.title}" for each in held])
            for heading, held in links.links.items()
        ),
        ("terms", [f"{term.name}  {term.meaning}" for term in links.terms]),
        (
            "knowledge",
            [
                f"{line_text(links.id, place, row, zone)}{superseded_text(row.superseded_by)}"
                for place, row in enumerate(links.knowledge, 1)
            ],
        ),
    ]
    return (
        f"{links.id}  {links.title}\n"
        + "".join(
            f"  {heading} ({len(lines)})\n" + "".join(f"    {line}\n" for line in lines)
            for heading, lines in sections
            if lines
        )
        + _types_text(links.types)
    )


def _types_text(types: Changed | None) -> str:
    """The types a work item changed: `types (N)`, each term and no term with its types, or
    `types  none changed`; empty for a work item with no commit (S-0329)."""
    if types is None:
        return ""
    if not types.types:
        return "  types  none changed\n"
    text = f"  types ({len(types.types)})\n"
    for place, each in enumerate(types.types):
        if place == 0 or types.types[place - 1].term != each.term:
            text += f"    {each.term or 'no term'}\n"
        detail = f"  {', '.join(each.detail)}" if each.detail else ""
        text += f"      {each.name}  {each.path}  {each.change}{detail}\n"
    return text


def term_about_text(links: TermLinks, zone: tzinfo = UTC) -> str:
    """The items line and the knowledge lines of a term, each left out for none.

    The day of a line is in the zone.
    """
    items = [f"{each.id}{_via(each.via)}" for each in links.items]
    knowledge = [
        f"    {_entry_text(line.entry, zone)}{_via(line.via)}\n" for line in links.knowledge
    ]
    return (
        _activities(links)
        + (f"  items  {', '.join(items)}\n" if items else "")
        + ("  knowledge\n" if knowledge else "")
        + "".join(knowledge)
        + _carried(links)
        + _modelled(links)
    )


def _activities(links: TermLinks) -> str:
    """The activities of a workflow, `activities (N)`, each in its place with who does it, the
    activities after it and those it goes back to; empty for none."""
    if not links.activities:
        return ""
    return f"  activities ({len(links.activities)})\n" + "".join(
        f"    {place}  {each.name}  by {', '.join(each.actors) or 'no actor'}"
        + (f"  then {', '.join(each.then)}" if each.then else "")
        + (f"  back to {', '.join(each.back_to)}" if each.back_to else "")
        + "\n"
        for place, each in enumerate(links.activities, 1)
    )


def _modelled(links: TermLinks) -> str:
    """The model of a term: `model (N)` for N types, each with its members and fields.

    Empty for none.
    """
    types = [(each, made) for each in links.model for made in each.types]
    if not types:
        return ""
    return f"  model ({len(types)})\n" + "".join(
        _type_line(each, made)
        + "".join(f"      {_member_text(one)}\n" for one in made.members)
        + "".join(f"      {one.name}: {one.annotation}\n" for one in made.fields)
        for each, made in types
    )


def _type_line(file: ModelFile, made: ModelType) -> str:
    """The line of a type: its name with its bases, its path, and the whole it was read from."""
    bases = f"({', '.join(made.bases)})" if made.bases else ""
    return f"    {made.name}{bases}  {file.path}{_via(file.via or '')}\n"


def _member_text(member: ModelMember) -> str:
    """A member as `NAME = VALUE`, the name alone when its value is no literal."""
    return member.name if member.value is None else f"{member.name} = {member.value}"


def _carried(links: TermLinks) -> str:
    """The files a term carries, `files (N)` and a line of each with its items; empty for none."""
    if not links.files:
        return ""
    return f"  files ({len(links.files)})\n" + "".join(
        f"    {each.path}  ({', '.join(each.items)})\n" for each in links.files
    )


def file_text(links: FileLinks, zone: tzinfo = UTC) -> str:
    """The lines that govern the file, then the items that touched it, or one line for none.

    The day of a line is in the zone.
    """
    lines = (
        governed_text(links.governed_by, zone)
        + "".join(_touching(each) for each in links.touched_by)
        + _carried_terms(links)
    )
    return lines or f"no commit of the record touched {links.path}\n"


def _carried_terms(links: FileLinks) -> str:
    """The terms a file carries, `terms (N)` and a line of each with its items; empty for none."""
    if not links.terms:
        return ""
    return f"terms ({len(links.terms)})\n" + "".join(
        f"    {each.name}  ({', '.join(each.items)})\n" for each in links.terms
    )


def _entry_text(entry: KnowledgeEntry, zone: tzinfo) -> str:
    """The line of an entry as line_text words it; a Spike decision, with no ref, lists its item."""
    row = KnowledgeRow(
        entry.kind,
        entry.noted,
        entry.text,
        entry.about,
        entry.governs,
        entry.mark,
        entry.supersedes,
        side=entry.side,
    )
    item, _, place = entry.ref.partition("#")
    if place:
        return line_text(item, int(place), row, zone)
    return line_text(entry.item, 1, row, zone).replace(line_ref(entry.item, 1), entry.item, 1)


def _via(via: str) -> str:
    """The mark of a term a line was reached through; empty for the term itself."""
    return f"  (via {via})" if via else ""


def _touching(touching: Touching) -> str:
    """The line of an item that touched a file, then each of its Tasks that did."""
    head = f"{touching.id}  {touching.commit or '-'}  {touching.title}\n"
    return head + "".join(f"  {task.id}  {task.commit}  {task.title}\n" for task in touching.tasks)
