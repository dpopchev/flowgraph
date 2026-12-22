"""The lines of the references and inputs between folders of text files, as text and as JSON.

Pure (S-0391). The first FIRST terms, folders, labels and inputs are listed and the rest are one
line with their count.
"""

from flowgraph.about.domains_tex_links import TextLink, TextRelating, TextRelation

FIRST = 10


def _plural(count: int, word: str) -> str:
    """The count with the word, in the plural past one."""
    return f"{count} {word}{'s' if count > 1 else ''}"


def _items(labels: tuple[str, ...], inputs: tuple[str, ...], indent: str) -> str:
    """The first labels a line each, then the first inputs as `input  PATH`, and the counts of
    the rest."""
    out = "".join(f"{indent}{one}\n" for one in labels[:FIRST])
    if len(labels) > FIRST:
        out += f"{indent}{len(labels) - FIRST} more labels\n"
    out += "".join(f"{indent}input  {one}\n" for one in inputs[:FIRST])
    if len(inputs) > FIRST:
        out += f"{indent}{len(inputs) - FIRST} more inputs\n"
    return out


def _link_text(link: TextLink) -> str:
    """The other term with the count of the labels referred and of the inputs, then the items."""
    said = ", ".join(
        part
        for part in (
            f"{_plural(len(link.labels), 'label')} referred" if link.labels else "",
            _plural(len(link.inputs), "input") if link.inputs else "",
        )
        if part
    )
    return f"        {link.term}  {said}\n{_items(link.labels, link.inputs, ' ' * 10)}"


def _relating_text(each: TextRelating) -> str:
    """A folder that relates to the domain, with the labels and the files of the domain."""
    return f"      related by  {each.domain}\n{_items(each.labels, each.inputs, ' ' * 8)}"


def links_text(found: TextRelation | None) -> str:
    """The lines of the terms a folder relates, under the line `relates`; empty for none."""
    if found is None:
        return ""
    folded = len(found.links) - FIRST
    return "".join(_link_text(each) for each in found.links[:FIRST]) + (
        f"        {_plural(folded, 'more term')} referred\n" if folded > 0 else ""
    )


def related_text(found: TextRelation | None) -> str:
    """The lines of the folders that relate to the domain; empty for none."""
    if found is None:
        return ""
    folded = len(found.related_by) - FIRST
    return "".join(_relating_text(each) for each in found.related_by[:FIRST]) + (
        f"      {_plural(folded, 'more folder')} refer to it\n" if folded > 0 else ""
    )


def _items_json(labels: tuple[str, ...], inputs: tuple[str, ...]) -> dict[str, object]:
    """The first labels and inputs and the count of the rest of each."""
    return {
        "labels": list(labels[:FIRST]),
        "labels_folded": max(len(labels) - FIRST, 0),
        "inputs": list(inputs[:FIRST]),
        "inputs_folded": max(len(inputs) - FIRST, 0),
    }


def links_json(found: TextRelation | None) -> dict[str, object]:
    """The terms a folder relates and the folders that relate to it; empty lists for None."""
    links = found.links if found else ()
    by = found.related_by if found else ()
    return {
        "relates": [
            {"term": one.term, **_items_json(one.labels, one.inputs)} for one in links[:FIRST]
        ],
        "relates_folded": max(len(links) - FIRST, 0),
        "related_by": [
            {"domain": one.domain, **_items_json(one.labels, one.inputs)} for one in by[:FIRST]
        ],
        "related_by_folded": max(len(by) - FIRST, 0),
    }
